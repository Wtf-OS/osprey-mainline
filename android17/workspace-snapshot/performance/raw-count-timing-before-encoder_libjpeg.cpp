/* SPDX-License-Identifier: LGPL-2.1-or-later */
/*
 * Copyright (C) 2020, Google Inc.
 *
 * JPEG encoding using libjpeg native API
 */

#include "encoder_libjpeg.h"

#include <fcntl.h>
#include <algorithm>
#include <array>
#ifdef __ARM_NEON
#include <arm_neon.h>
#endif
#include <chrono>
#include <libyuv/planar_functions.h>
#include <iomanip>
#include <iostream>
#include <sstream>
#include <string.h>
#include <unistd.h>
#include <vector>

#include <libcamera/base/log.h>
#include <libcamera/base/utils.h>

#include <libcamera/camera.h>
#include <libcamera/formats.h>
#include <libcamera/pixel_format.h>

#include "libcamera/internal/formats.h"
#include "libcamera/internal/mapped_framebuffer.h"

#include "../camera_buffer.h"

using namespace libcamera;

LOG_DECLARE_CATEGORY(JPEG)

namespace {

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


void expandJpegRow(const uint8_t *source, uint8_t *destination,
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

struct JPEGPixelFormatInfo {
	J_COLOR_SPACE colorSpace;
	const PixelFormatInfo &pixelFormatInfo;
	bool nvSwap;
};

const std::map<PixelFormat, JPEGPixelFormatInfo> pixelInfo{
	{ formats::R8, { JCS_GRAYSCALE, PixelFormatInfo::info(formats::R8), false } },

	{ formats::RGB888, { JCS_EXT_BGR, PixelFormatInfo::info(formats::RGB888), false } },
	{ formats::BGR888, { JCS_EXT_RGB, PixelFormatInfo::info(formats::BGR888), false } },

	{ formats::NV12, { JCS_YCbCr, PixelFormatInfo::info(formats::NV12), false } },
	{ formats::NV21, { JCS_YCbCr, PixelFormatInfo::info(formats::NV21), true } },
	{ formats::NV16, { JCS_YCbCr, PixelFormatInfo::info(formats::NV16), false } },
	{ formats::NV61, { JCS_YCbCr, PixelFormatInfo::info(formats::NV61), true } },
	{ formats::NV24, { JCS_YCbCr, PixelFormatInfo::info(formats::NV24), false } },
	{ formats::NV42, { JCS_YCbCr, PixelFormatInfo::info(formats::NV42), true } },
};

const struct JPEGPixelFormatInfo &findPixelInfo(const PixelFormat &format)
{
	static const struct JPEGPixelFormatInfo invalidPixelFormat {
		JCS_UNKNOWN, PixelFormatInfo(), false
	};

	const auto iter = pixelInfo.find(format);
	if (iter == pixelInfo.end()) {
		LOG(JPEG, Error) << "Unsupported pixel format for JPEG encoder: "
				 << format;
		return invalidPixelFormat;
	}

	return iter->second;
}

} /* namespace */

EncoderLibJpeg::EncoderLibJpeg(size_t maxJpegBufferSize)
	: maxJpegBufferSize_(maxJpegBufferSize)
{
	/* \todo Expand error handling coverage with a custom handler. */
	compress_.err = jpeg_std_error(&jerr_);

	jpeg_create_compress(&compress_);
}

EncoderLibJpeg::~EncoderLibJpeg()
{
	jpeg_destroy_compress(&compress_);
}

int EncoderLibJpeg::configure(const StreamConfiguration &cfg)
{
	const struct JPEGPixelFormatInfo info = findPixelInfo(cfg.pixelFormat);
	if (info.colorSpace == JCS_UNKNOWN)
		return -ENOTSUP;

	compress_.image_width = cfg.size.width;
	compress_.image_height = cfg.size.height;
	compress_.in_color_space = info.colorSpace;

	compress_.input_components = info.colorSpace == JCS_GRAYSCALE ? 1 : 3;

	jpeg_set_defaults(&compress_);

	pixelFormatInfo_ = &info.pixelFormatInfo;

	nv_ = pixelFormatInfo_->numPlanes() == 2;
	limitedRange_ = nv_ && cfg.colorSpace && cfg.colorSpace->range == ColorSpace::Range::Limited;
	nvSwap_ = info.nvSwap;
	raw420_ = cfg.pixelFormat == formats::NV12 || cfg.pixelFormat == formats::NV21;
	compress_.raw_data_in = raw420_;
	strides_[0] = cfg.stride;
	const unsigned int packedStride = pixelFormatInfo_->stride(cfg.size.width, 0);
	if (!packedStride || cfg.stride < packedStride)
		return -EINVAL;
	strides_[1] = nv_ ? cfg.stride * pixelFormatInfo_->stride(cfg.size.width, 1) / packedStride : 0;

	return 0;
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
