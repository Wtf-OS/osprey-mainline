#include <arm_neon.h>

#include <cstdio>
#include <cstdlib>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cassert>
#include <algorithm>
#include <array>
#include <chrono>
#include <span>
#include <vector>
#include <limits>
#include <jpeglib.h>
#include <libyuv/planar_functions.h>
#include <libcamera/base/utils.h>
using namespace libcamera;
struct QuietLog { template<typename T> QuietLog &operator<<(const T &) { return *this; } };
#define LOG(a,b) QuietLog{}
struct Info {
    struct Plane { unsigned verticalSubSampling; } planes[2]={{1},{2}};
    unsigned count=1;
    unsigned numPlanes() const { return count; }
    unsigned stride(unsigned width,unsigned) const { return width; }
};
struct SourceBuffer { std::vector<std::span<uint8_t>> data; bool valid=true; };
struct CameraBuffer {
    std::span<uint8_t> data;
    std::span<uint8_t> plane(unsigned) { return data; }
    size_t jpegBufferSize(size_t maximum) { return std::min(data.size(),maximum); }
};
struct MappedFrameBuffer {
    enum class MapFlag { Read };
    SourceBuffer *source;
    MappedFrameBuffer(SourceBuffer *s,MapFlag):source(s) {}
    bool isValid() { return source->valid; }
    int error() { return -EIO; }
    auto &planes() { return source->data; }
};
struct camera3_jpeg_blob { uint16_t id; uint32_t size; };
struct Camera3RequestDescriptor { struct StreamBuffer { SourceBuffer *srcBuffer; CameraBuffer *dstBuffer; }; };
class EncoderLibJpeg {
public:
    jpeg_compress_struct compress_{};
    jpeg_error_mgr errors{};
    Info info;
    const Info *pixelFormatInfo_=&info;
    size_t maxJpegBufferSize_=std::numeric_limits<size_t>::max();
    unsigned strides_[2]{};
    bool raw420_=false,nv_=false,nvSwap_=false,limitedRange_=false;
    EncoderLibJpeg(unsigned width,unsigned height) {
        compress_.err=jpeg_std_error(&errors);jpeg_create_compress(&compress_);
        compress_.image_width=width;compress_.image_height=height;
        compress_.in_color_space=JCS_RGB;compress_.input_components=3;
        jpeg_set_defaults(&compress_);strides_[0]=width*3;
    }
    ~EncoderLibJpeg() { jpeg_destroy_compress(&compress_); }
    void compressRGB(const std::vector<std::span<uint8_t>> &);
    void compressNV(const std::vector<std::span<uint8_t>> &);
    int compressNVRaw(const std::vector<std::span<uint8_t>> &);
    int encode(Camera3RequestDescriptor::StreamBuffer *,std::span<const uint8_t>,unsigned);
    int encode(const std::vector<std::span<uint8_t>> &,std::span<uint8_t>,std::span<const uint8_t>,unsigned);
};
class JpegDestination : public jpeg_destination_mgr
{
public:
	explicit JpegDestination(std::span<uint8_t> buffer)
		: buffer_(buffer)
	{
		init_destination = [](j_compress_ptr cinfo) {
			auto *dest = static_cast<JpegDestination *>(cinfo->dest);
			dest->next_output_byte = dest->buffer_.data();
			dest->free_in_buffer = dest->buffer_.size();
		};
		empty_output_buffer = [](j_compress_ptr cinfo) -> boolean {
			auto *dest = static_cast<JpegDestination *>(cinfo->dest);
			dest->overflow_ |= dest->spilling_;
			dest->spilling_ = true;
			/* Finish safely into fixed scratch rather than reallocating HAL memory. */
			dest->next_output_byte = dest->scratch_.data();
			dest->free_in_buffer = dest->scratch_.size();
			return TRUE;
		};
		term_destination = [](j_compress_ptr) {};
	}

	int size() const
	{
		if (overflow_ || (spilling_ && free_in_buffer != scratch_.size()))
			return -ENOSPC;
		return spilling_ ? buffer_.size() : buffer_.size() - free_in_buffer;
	}

private:
	std::span<uint8_t> buffer_;
	std::array<JOCTET, 4096> scratch_;
	bool spilling_ = false;
	bool overflow_ = false;
};


constexpr uint8_t expandJpegLuma(uint8_t sample)
{
	return std::clamp(((int(sample) - 16) * 298 + 128) >> 8, 0, 255);
}

constexpr uint8_t expandJpegChroma(uint8_t sample)
{
	return std::clamp((int(sample) * 292 - 4480) >> 8, 0, 255);
}


void expandJpegRowOld(const uint8_t *source, uint8_t *destination,
		   unsigned int width, bool chroma)
{
	unsigned int x = 0;
#ifdef __ARM_NEON
	const int16_t scale = chroma ? 292 : 298;
	const int32x4_t bias = vdupq_n_s32(chroma ? -4480 : -4640);
	for (; x + 8 <= width; x += 8) {
		const int16x8_t samples = vreinterpretq_s16_u16(vmovl_u8(vld1_u8(source + x)));
		const int32x4_t low = vmlal_n_s16(bias, vget_low_s16(samples), scale);
		const int32x4_t high = vmlal_n_s16(bias, vget_high_s16(samples), scale);
		const uint16x8_t expanded = vcombine_u16(vqshrun_n_s32(low, 8),
						       vqshrun_n_s32(high, 8));
		vst1_u8(destination + x, vqmovn_u16(expanded));
	}
#endif
	for (; x < width; ++x)
		destination[x] = chroma ? expandJpegChroma(source[x]) : expandJpegLuma(source[x]);
}

void expandJpegRowCandidate(const uint8_t *source, uint8_t *destination,
		   unsigned int width, bool chroma)
{
	unsigned int x = 0;
#ifdef __ARM_NEON
	const int16_t scale = chroma ? 18688 : 19072;
	const int16x8_t center = vdupq_n_s16(chroma ? 128 : 16);
	const int16x8_t offset = vdupq_n_s16(chroma ? 128 : 0);
	for (; x + 8 <= width; x += 8) {
		const int16x8_t samples = vreinterpretq_s16_u16(vmovl_u8(vld1_u8(source + x)));
		const int16x8_t centered = vshlq_n_s16(vsubq_s16(samples, center), 6);
		const int16x8_t scaled = vqdmulhq_n_s16(centered, scale);
		vst1_u8(destination + x, vqmovun_s16(vaddq_s16(vrshrq_n_s16(scaled, 5), offset)));
	}
#endif
	for (; x < width; ++x)
		destination[x] = chroma ? expandJpegChroma(source[x]) : expandJpegLuma(source[x]);
}


static bool candidateEnabled;
void expandJpegRow(const uint8_t *src,uint8_t *dst,unsigned width,bool chroma) {
 (candidateEnabled?expandJpegRowCandidate:expandJpegRowOld)(src,dst,width,chroma);
}
void EncoderLibJpeg::compressRGB(const std::vector<std::span<uint8_t>> &planes)
{
	unsigned char *src = const_cast<unsigned char *>(planes[0].data());
	unsigned int stride = strides_[0];

	JSAMPROW row_pointer[1];

	while (compress_.next_scanline < compress_.image_height) {
		row_pointer[0] = &src[compress_.next_scanline * stride];
		jpeg_write_scanlines(&compress_, row_pointer, 1);
	}
}

/*
 * Compress the incoming buffer from a supported NV format.
 * This naively unpacks the semi-planar NV12 to a YUV888 format for libjpeg.
 */
void EncoderLibJpeg::compressNV(const std::vector<std::span<uint8_t>> &planes)
{
	std::vector<uint8_t> tmprowbuf(compress_.image_width * 3);

	/*
	 * \todo Use the raw api, and only unpack the cb/cr samples to new line
	 * buffers. If possible, see if we can set appropriate pixel strides
	 * too to save even that copy.
	 *
	 * Possible hints at:
	 * https://sourceforge.net/p/libjpeg/mailman/message/30815123/
	 */
	unsigned int y_stride = strides_[0];
	unsigned int c_stride = strides_[1];

	unsigned int horzSubSample = 2 * compress_.image_width / pixelFormatInfo_->stride(compress_.image_width, 1);
	unsigned int vertSubSample = pixelFormatInfo_->planes[1].verticalSubSampling;

	unsigned int c_inc = horzSubSample == 1 ? 2 : 0;
	unsigned int cb_pos = nvSwap_ ? 1 : 0;
	unsigned int cr_pos = nvSwap_ ? 0 : 1;

	const unsigned char *src = planes[0].data();
	const unsigned char *src_c = planes[1].data();

	JSAMPROW row_pointer[1];
	row_pointer[0] = tmprowbuf.data();

	for (unsigned int y = 0; y < compress_.image_height; y++) {
		unsigned char *dst = tmprowbuf.data();

		const unsigned char *src_y = src + y * y_stride;
		const unsigned char *src_cb = src_c + (y / vertSubSample) * c_stride + cb_pos;
		const unsigned char *src_cr = src_c + (y / vertSubSample) * c_stride + cr_pos;

		for (unsigned int x = 0; x < compress_.image_width; x += 2) {
			dst[0] = *src_y;
			dst[1] = *src_cb;
			dst[2] = *src_cr;
			src_y++;
			src_cb += c_inc;
			src_cr += c_inc;
			dst += 3;

			dst[0] = *src_y;
			dst[1] = *src_cb;
			dst[2] = *src_cr;
			src_y++;
			src_cb += 2;
			src_cr += 2;
			dst += 3;
		}

		if (limitedRange_) {
			for (unsigned int x = 0; x < compress_.image_width; ++x) {
				tmprowbuf[x * 3] = expandJpegLuma(tmprowbuf[x * 3]);
				tmprowbuf[x * 3 + 1] = expandJpegChroma(tmprowbuf[x * 3 + 1]);
				tmprowbuf[x * 3 + 2] = expandJpegChroma(tmprowbuf[x * 3 + 2]);
			}
		}
		jpeg_write_scanlines(&compress_, row_pointer, 1);
	}
}


int EncoderLibJpeg::compressNVRaw(const std::vector<std::span<uint8_t>> &planes)
{
	const unsigned int width = compress_.image_width, height = compress_.image_height;
	const unsigned int cw = (width + 1) / 2, ch = (height + 1) / 2;
	if (!width || !height || planes.size() != 2 ||
	    strides_[0] < width || strides_[1] < cw * 2 ||
	    planes[0].size() < size_t(height - 1) * strides_[0] + width ||
	    planes[1].size() < size_t(ch - 1) * strides_[1] + cw * 2)
		return -EINVAL;

	const unsigned int yWidth = (width + 15) & ~15U, cWidth = yWidth / 2;
	std::vector<uint8_t> yBlock(yWidth * 16), cbBlock(cWidth * 8), crBlock(cWidth * 8);
	std::array<JSAMPROW, 16> yRows;
	std::array<JSAMPROW, 8> cbRows, crRows;
	for (unsigned int row = 0; row < 16; ++row)
		yRows[row] = yBlock.data() + row * yWidth;
	for (unsigned int row = 0; row < 8; ++row) {
		cbRows[row] = cbBlock.data() + row * cWidth;
		crRows[row] = crBlock.data() + row * cWidth;
	}
	JSAMPARRAY rows[] = { yRows.data(), cbRows.data(), crRows.data() };
	while (compress_.next_scanline < height) {
		const unsigned int first = compress_.next_scanline;
		for (unsigned int row = 0; row < 16; ++row) {
			const unsigned int inputRow = std::min(first + row, height - 1);
			const uint8_t *source = planes[0].data() + inputRow * strides_[0];
			if (limitedRange_)
				expandJpegRow(source, yRows[row], width, false);
			else
				memcpy(yRows[row], source, width);
			std::fill(yRows[row] + width, yRows[row] + yWidth, yRows[row][width - 1]);
		}
		const unsigned int count = std::min(8U, ch - first / 2);
		libyuv::SplitUVPlane(planes[1].data() + (first / 2) * strides_[1], strides_[1],
				    nvSwap_ ? crBlock.data() : cbBlock.data(), cWidth,
				    nvSwap_ ? cbBlock.data() : crBlock.data(), cWidth, cw, count);
		for (unsigned int row = 0; row < count; ++row) {
			if (limitedRange_) {
				expandJpegRow(cbRows[row], cbRows[row], cw, true);
				expandJpegRow(crRows[row], crRows[row], cw, true);
			}
			std::fill(cbRows[row] + cw, cbRows[row] + cWidth, cbRows[row][cw - 1]);
			std::fill(crRows[row] + cw, crRows[row] + cWidth, crRows[row][cw - 1]);
		}
		for (unsigned int row = count; row < 8; ++row) {
			memcpy(cbRows[row], cbRows[count - 1], cWidth);
			memcpy(crRows[row], crRows[count - 1], cWidth);
		}
		if (jpeg_write_raw_data(&compress_, rows, 16) != 16)
			return -EIO;
	}
	return 0;
}

int EncoderLibJpeg::encode(Camera3RequestDescriptor::StreamBuffer *buffer,
			   std::span<const uint8_t> exifData,
			   unsigned int quality)
{
	MappedFrameBuffer frame(buffer->srcBuffer,
				MappedFrameBuffer::MapFlag::Read);
	if (!frame.isValid()) {
		LOG(JPEG, Error) << "Failed to map FrameBuffer : "
				 << strerror(frame.error());
		return frame.error();
	}

	const auto destination = buffer->dstBuffer->plane(0);
	const size_t capacity = buffer->dstBuffer->jpegBufferSize(maxJpegBufferSize_);
	if (capacity <= sizeof(camera3_jpeg_blob) || capacity > destination.size())
		return -ENOSPC;
	return encode(frame.planes(), destination.first(capacity - sizeof(camera3_jpeg_blob)),
		      exifData, quality);
}

int EncoderLibJpeg::encode(const std::vector<std::span<uint8_t>> &src,
			   std::span<uint8_t> dest, std::span<const uint8_t> exifData,
			   unsigned int quality)
{
	if (!pixelFormatInfo_ || src.size() != pixelFormatInfo_->numPlanes() ||
	    dest.empty() || !dest.data() || dest.size() > std::numeric_limits<int>::max() ||
	    !compress_.image_width || !compress_.image_height ||
	    compress_.image_width > JPEG_MAX_DIMENSION || compress_.image_height > JPEG_MAX_DIMENSION ||
	    quality > 100)
		return -EINVAL;
	if (exifData.size() > 65533)
		return -E2BIG;

	const auto started = std::chrono::steady_clock::now();
	JpegDestination destination(dest);
	compress_.dest = &destination;
	auto cleanup = utils::scope_exit{ [&]() {
		jpeg_abort_compress(&compress_);
		compress_.dest = nullptr;
	} };

	jpeg_set_quality(&compress_, quality, TRUE);

	jpeg_start_compress(&compress_, TRUE);

	if (exifData.size())
		/* Store Exif data in the JPEG_APP1 data block. */
		jpeg_write_marker(&compress_, JPEG_APP0 + 1,
				  static_cast<const JOCTET *>(exifData.data()),
				  exifData.size());

	LOG(JPEG, Debug) << "JPEG Encode Starting:" << compress_.image_width
			 << "x" << compress_.image_height;

	if (raw420_) {
		int ret = compressNVRaw(src);
		if (ret < 0)
			return ret;
	} else if (nv_)
		compressNV(src);
	else
		compressRGB(src);

	jpeg_finish_compress(&compress_);
	LOG(JPEG, Debug) << "JPEG raw420=" << raw420_ << " size="
		<< compress_.image_width << "x" << compress_.image_height << " encode-us="
		<< std::chrono::duration_cast<std::chrono::microseconds>(
			std::chrono::steady_clock::now() - started).count();

	return destination.size();
}

int main() {
 const unsigned width=4152,height=3120;
 EncoderLibJpeg encoder(width,height);
 encoder.info.count=2;encoder.nv_=encoder.raw420_=encoder.limitedRange_=true;
 encoder.compress_.in_color_space=JCS_YCbCr;jpeg_set_defaults(&encoder.compress_);
 encoder.compress_.raw_data_in=TRUE;encoder.strides_[0]=encoder.strides_[1]=width;
 std::vector<uint8_t> y(width*height),uv(width*height/2),output(width*height*2),reference;
 std::vector<std::span<uint8_t>> planes{y,uv};
 uint32_t random=1;
 for(int noise=0;noise<2;++noise) {
  for(unsigned row=0;row<height;++row)for(unsigned col=0;col<width;++col) {
   random=random*1664525+1013904223;
   y[row*width+col]=noise?random>>24:16+(row/8+col/8)%220;
  }
  for(auto &v:uv){random=random*1664525+1013904223;v=noise?random>>24:112+((random>>24)&31);}
  for(int iteration=0;iteration<6;++iteration) {
   long long timing[2];
   for(int order=0;order<2;++order) {
    candidateEnabled=(iteration+order)%2;
    const auto start=std::chrono::steady_clock::now();
    int size=encoder.encode(planes,output,{},90);assert(size>0);
    timing[candidateEnabled]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
    if(order==0)reference.assign(output.begin(),output.begin()+size);
    else {assert(size==int(reference.size()));assert(std::equal(reference.begin(),reference.end(),output.begin()));}
   }
   printf("noise=%d iteration=%d old-us=%lld candidate-us=%lld bytes=%zu\n",noise,iteration,timing[0],timing[1],reference.size());
  }
 }
 puts("Complete production JPEG output is byte-identical for both inputs and every repeat");
}
