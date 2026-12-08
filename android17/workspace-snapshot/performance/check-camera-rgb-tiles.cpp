
#include <algorithm>
#include <array>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <memory>
#include <mutex>
#include <condition_variable>
#include <thread>
#include <vector>
#include <libyuv/convert_from_argb.h>
#include <libyuv/planar_functions.h>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
struct Rectangle { unsigned width,height; int x,y; };
static bool injectError=false;
// shortcut: saturation is uncalibrated; replace after sensor CCM measurements.
static constexpr int8_t colourMatrix[] = {
    74, -7, -3, 0, -1, 69, -4, 0,
    -1, -7, 72, 0, 0, 0, 0, 64,
};

static_assert(colourMatrix[3] == 0 && colourMatrix[7] == 0 && colourMatrix[11] == 0);
static_assert(colourMatrix[12] == 0 && colourMatrix[13] == 0 && colourMatrix[14] == 0 && colourMatrix[15] == 64);

// The fixed matrix must not overflow the int16 arithmetic below.
static_assert([] {
    for (unsigned int row = 0; row < 3; ++row) {
        unsigned int bound = 0;
        for (unsigned int col = 0; col < 3; ++col) {
            const int coefficient = colourMatrix[row * 4 + col];
            bound += coefficient < 0 ? -coefficient : coefficient;
        }
        if (bound > 128) return false;
    }
    return true;
}());

#if defined(__ARM_NEON)
static uint8x8x4_t correctColour8(uint8x8x4_t p)
{
    const int16x8_t b = vreinterpretq_s16_u16(vmovl_u8(p.val[0]));
    const int16x8_t g = vreinterpretq_s16_u16(vmovl_u8(p.val[1]));
    const int16x8_t r = vreinterpretq_s16_u16(vmovl_u8(p.val[2]));
    p.val[0] = vqshrun_n_s16(vmlaq_n_s16(vmlaq_n_s16(vmulq_n_s16(b, colourMatrix[0]), g, colourMatrix[1]), r, colourMatrix[2]), 6);
    p.val[1] = vqshrun_n_s16(vmlaq_n_s16(vmlaq_n_s16(vmulq_n_s16(b, colourMatrix[4]), g, colourMatrix[5]), r, colourMatrix[6]), 6);
    p.val[2] = vqshrun_n_s16(vmlaq_n_s16(vmlaq_n_s16(vmulq_n_s16(b, colourMatrix[8]), g, colourMatrix[9]), r, colourMatrix[10]), 6);
    return p;
}

static uint8x8_t colourLuma8(const uint8x8x4_t &p)
{
    uint16x8_t y = vmull_u8(p.val[0], vdup_n_u8(25));
    y = vmlal_u8(y, p.val[1], vdup_n_u8(129));
    y = vmlal_u8(y, p.val[2], vdup_n_u8(66));
    return vshrn_n_u16(vaddq_u16(y, vdupq_n_u16(0x1080)), 8);
}

// The caller overwrites RGB or reuses it as scratch after conversion.
static int colourToNv12Fused(const uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
                            uint8_t *uv, int uvStride, int width, int height)
{
    for (int row = 0; row < height; row += 2) {
        const uint8_t *first = rgb + size_t(row) * rgbStride;
        const bool secondRow = row + 1 < height;
        const uint8_t *second = first + (secondRow ? rgbStride : 0);
        for (int x = 0; x < width; x += 8) {
            const auto top = correctColour8(vld4_u8(first + x * 4));
            const auto bottom = secondRow ? correctColour8(vld4_u8(second + x * 4)) : top;
            vst1_u8(y + size_t(row) * yStride + x, colourLuma8(top));
            if (secondRow) {
                vst1_u8(y + size_t(row + 1) * yStride + x, colourLuma8(bottom));
            }
            const auto average = [](uint8x8_t a, uint8x8_t b) {
                return vreinterpret_s16_u16(vrshr_n_u16(vadd_u16(vpaddl_u8(a), vpaddl_u8(b)), 2));
            };
            const int16x4_t b = average(top.val[0], bottom.val[0]);
            const int16x4_t g = average(top.val[1], bottom.val[1]);
            const int16x4_t r = average(top.val[2], bottom.val[2]);
            const int16x4_t u = vmls_n_s16(vmls_n_s16(vmul_n_s16(b, 112), g, 74), r, 38);
            const int16x4_t v = vmls_n_s16(vmls_n_s16(vmul_n_s16(r, 112), g, 94), b, 18);
            const uint8x8_t planar = vshrn_n_u16(vaddq_u16(
                vreinterpretq_u16_s16(vcombine_s16(u, v)), vdupq_n_u16(0x8000)), 8);
            const uint8x8_t interleaved = vzip_u8(planar, vext_u8(planar, planar, 4)).val[0];
            vst1_u8(uv + size_t(row / 2) * uvStride + x, interleaved);
        }
    }
    return 0;
}
#endif

static int colourActual(uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
			uint8_t *uv, int uvStride, int width, int height, bool colourBoost)
{
	if (!rgb || !y || !uv || width <= 0 || height <= 0)
		return -EINVAL;
	if (!colourBoost)
		return libyuv::ARGBToNV12(rgb, rgbStride, y, yStride, uv, uvStride, width, height);

#if defined(__ARM_NEON)
    if (!(width & 7) && rgbStride / 4 >= width && yStride >= width && uvStride >= width)
        return colourToNv12Fused(rgb, rgbStride, y, yStride, uv, uvStride, width, height);
#endif

	// Keep corrected RGB rows hot instead of rereading a full intermediate image.
	for (int row = 0; row < height; row += 2) {
		uint8_t *source = rgb + size_t(row) * rgbStride;
		const int rows = std::min(2, height - row);
		int ret = libyuv::ARGBColorMatrix(source, rgbStride, source, rgbStride,
						colourMatrix, width, rows);
		if (ret)
			return ret;
		ret = libyuv::ARGBToNV12(source, rgbStride, y + size_t(row) * yStride, yStride,
					uv + size_t(row / 2) * uvStride, uvStride, width, rows);
		if (ret)
			return ret;
	}
	return 0;
}

static int colourToNv12(uint8_t *r,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 return injectError?-EIO:colourActual(r,rs,y,ys,uv,us,w,h,boost);
}
struct Result { std::vector<uint8_t> output; std::vector<uint64_t> stats; int error; size_t rgbBytes; };

namespace Control {

struct Debayer { struct DebayerInputConfig { unsigned stride,bpp; struct {unsigned width,height;} patternSize; }; };
struct Stats {
 unsigned height,bytes,pattern; std::vector<uint64_t> data;
 Stats(unsigned h,unsigned n,unsigned p):height(h),bytes(n),pattern(p),data(h*8*2){}
 void record(unsigned y,const uint8_t *src[],unsigned thread,unsigned which) {
  assert(y<height&&thread<8);uint64_t value=123;
  for(unsigned r=0;r<=pattern;r++)for(unsigned x=0;x<bytes;x++)value=(value^src[r][x])*1099511628211ULL;
  data[(thread*height+y)*2+which]=value;
 }
 void processLine0(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,0);}
 void processLine2(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,1);}
};
struct DebayerCpu {
 struct CcmColumn{int16_t r,g,b;};
 std::array<CcmColumn,256> redCcm_,greenCcm_,blueCcm_;
 std::array<uint8_t,256> red_,green_,blue_,gammaLut_;
 Rectangle window_;
 Debayer::DebayerInputConfig inputConfig_;
 struct {unsigned stride;} outputConfig_;
 bool nv12Output_,colourBoost_,ccm_,alpha_;
 unsigned nv12Stride_,rowPattern_,workPending_;
 int conversionResult_=0;
 std::mutex workPendingMutex_; std::condition_variable workPendingCv_;
 std::vector<uint8_t> nv12Buffer_;
 std::unique_ptr<Stats> stats_;
 DebayerCpu() {
  for(unsigned i=0;i<256;i++) {
   redCcm_[i]={int16_t(i*3),int16_t(-int(i)/5),int16_t(i/7)};
   greenCcm_[i]={int16_t(-int(i)/4),int16_t(i*2),int16_t(-int(i)/6)};
   blueCcm_[i]={int16_t(i/9),int16_t(-int(i)/8),int16_t(i*2)};
   red_[i]=uint8_t(i*3);green_[i]=uint8_t(i*5);blue_[i]=uint8_t(i*7);gammaLut_[i]=uint8_t(i*17);
  }
 }
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_BGBG_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GRGR_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GBGB_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_RGRG_BGR888(uint8_t*,const uint8_t*[]);

 template<bool a,bool c> void row(unsigned pattern,uint8_t *dst,const uint8_t *src[]) {
  switch(pattern) {
   case 0:debayer10P_BGBG_BGR888<a,c>(dst,src);break;
   case 1:debayer10P_GRGR_BGR888<a,c>(dst,src);break;
   case 2:debayer10P_GBGB_BGR888<a,c>(dst,src);break;
   case 3:debayer10P_RGRG_BGR888<a,c>(dst,src);break;
  }
 }
 void dispatch(unsigned line,uint8_t *dst,const uint8_t *src[]) {
  unsigned pattern=rowPattern_^ (line&1);
  if(alpha_){if(ccm_)row<true,true>(pattern,dst,src);else row<true,false>(pattern,dst,src);}
  else {if(ccm_)row<false,true>(pattern,dst,src);else row<false,false>(pattern,dst,src);}
 }
 void debayer0(uint8_t*d,const uint8_t*s[]){dispatch(0,d,s);}
 void debayer1(uint8_t*d,const uint8_t*s[]){dispatch(1,d,s);}
 void debayer2(uint8_t*d,const uint8_t*s[]){dispatch(2,d,s);}
 void debayer3(uint8_t*d,const uint8_t*s[]){dispatch(3,d,s);}
};
struct DebayerCpuThread {
 DebayerCpu *debayer_;unsigned threadIndex_,yStart_,yEnd_,lineBufferLength_,lineBufferPadding_,lineBufferIndex_;
 static constexpr unsigned kMaxLineBuffers=5;
 std::vector<uint8_t> lineBuffers_[kMaxLineBuffers],rgbRows_;
 bool enableInputMemcpy_;
 DebayerCpuThread(DebayerCpu*d,unsigned i,bool copy):debayer_(d),threadIndex_(i),enableInputMemcpy_(copy){}
 void configure(unsigned,unsigned);
 void setupInputMemcpy(const uint8_t *[]);
 void shiftLinePointers(const uint8_t *[],const uint8_t *);
 void memcpyNextLine(const uint8_t *[]);
 void process(uint32_t,const uint8_t*,uint8_t*);
 void process2(uint32_t,const uint8_t*,uint8_t*);
 void process4(uint32_t,const uint8_t*,uint8_t*);
 
};
#define GAMMA(value) \
	*dst++ = gammaLut_[std::clamp(value, 0, static_cast<int>(gammaLut_.size()) - 1)]

#define STORE_PIXEL(b_, g_, r_)                         \
	if constexpr (ccmEnabled) {                     \
		const CcmColumn &blue = blueCcm_[b_];   \
		const CcmColumn &green = greenCcm_[g_]; \
		const CcmColumn &red = redCcm_[r_];     \
		GAMMA(blue.b + green.b + red.b);        \
		GAMMA(blue.g + green.g + red.g);        \
		GAMMA(blue.r + green.r + red.r);        \
	} else {                                        \
		*dst++ = blue_[b_];                     \
		*dst++ = green_[g_];                    \
		*dst++ = red_[r_];                      \
	}                                               \
	if constexpr (addAlphaByte)                     \
		*dst++ = 255;                           \
	x++;

/*
 * RGR
 * GBG
 * RGR
 */
#define BGGR_BGR888(p, n, div)                                                 \
	STORE_PIXEL(                                                           \
		curr[x] / (div),                                               \
		(prev[x] + curr[x - p] + curr[x + n] + next[x]) / (4 * (div)), \
		(prev[x - p] + prev[x + n] + next[x - p] + next[x + n]) / (4 * (div)))

/*
 * GBG
 * RGR
 * GBG
 */
#define GRBG_BGR888(p, n, div)                     \
	STORE_PIXEL(                               \
		(prev[x] + next[x]) / (2 * (div)), \
		curr[x] / (div),                   \
		(curr[x - p] + curr[x + n]) / (2 * (div)))

/*
 * GRG
 * BGB
 * GRG
 */
#define GBRG_BGR888(p, n, div)                             \
	STORE_PIXEL(                                       \
		(curr[x - p] + curr[x + n]) / (2 * (div)), \
		curr[x] / (div),                           \
		(prev[x] + next[x]) / (2 * (div)))

/*
 * BGB
 * GRG
 * BGB
 */
#define RGGB_BGR888(p, n, div)                                                         \
	STORE_PIXEL(                                                                   \
		(prev[x - p] + prev[x + n] + next[x - p] + next[x + n]) / (4 * (div)), \
		(prev[x] + curr[x - p] + curr[x + n] + next[x]) / (4 * (div)),         \
		curr[x] / (div))

template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_BGBG_BGR888(uint8_t *dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	/*
	 * For the first pixel getting a pixel from the previous column uses
	 * x - 2 to skip the 5th byte with least-significant bits for 4 pixels.
	 * Same for last pixel (uses x + 2) and looking at the next column.
	 */
	for (int x = 0; x < widthInBytes;) {
		/* First pixel */
		BGGR_BGR888(2, 1, 1)
		/* Second pixel BGGR -> GBRG */
		GBRG_BGR888(1, 1, 1)
		/* Same thing for third and fourth pixels */
		BGGR_BGR888(1, 1, 1)
		GBRG_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_GRGR_BGR888(uint8_t *dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* First pixel */
		GRBG_BGR888(2, 1, 1)
		/* Second pixel GRBG -> RGGB */
		RGGB_BGR888(1, 1, 1)
		/* Same thing for third and fourth pixels */
		GRBG_BGR888(1, 1, 1)
		RGGB_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_GBGB_BGR888(uint8_t *dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* Even pixel */
		GBRG_BGR888(2, 1, 1)
		/* Odd pixel GBGR -> BGGR */
		BGGR_BGR888(1, 1, 1)
		/* Same thing for next 2 pixels */
		GBRG_BGR888(1, 1, 1)
		BGGR_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_RGRG_BGR888(uint8_t *dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* Even pixel */
		RGGB_BGR888(2, 1, 1)
		/* Odd pixel RGGB -> GRBG */
		GRBG_BGR888(1, 1, 1)
		/* Same thing for next 2 pixels */
		RGGB_BGR888(1, 1, 1)
		GRBG_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
void DebayerCpuThread::configure(unsigned int yStart, unsigned int yEnd)
{
	Debayer::DebayerInputConfig &inputConfig = debayer_->inputConfig_;

	yStart_ = yStart;
	yEnd_ = yEnd;

	/* pad with patternSize.Width on both left and right side */
	lineBufferPadding_ = inputConfig.patternSize.width * inputConfig.bpp / 8;
	lineBufferLength_ = debayer_->window_.width * inputConfig.bpp / 8 +
			    2 * lineBufferPadding_;

	if (enableInputMemcpy_) {
		for (unsigned int i = 0; i <= inputConfig.patternSize.height; i++)
			lineBuffers_[i].resize(lineBufferLength_);
	}
}
void DebayerCpuThread::setupInputMemcpy(const uint8_t *linePointers[])
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	if (!enableInputMemcpy_)
		return;

	for (unsigned int i = 0; i < patternHeight; i++) {
		memcpy(lineBuffers_[i].data(),
		       linePointers[i + 1] - lineBufferPadding_,
		       lineBufferLength_);
		linePointers[i + 1] = lineBuffers_[i].data() + lineBufferPadding_;
	}

	/* Point lineBufferIndex_ to first unused lineBuffer */
	lineBufferIndex_ = patternHeight;
}
void DebayerCpuThread::shiftLinePointers(const uint8_t *linePointers[], const uint8_t *src)
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	for (unsigned int i = 0; i < patternHeight; i++)
		linePointers[i] = linePointers[i + 1];

	linePointers[patternHeight] =
		src + (patternHeight / 2) * (int)debayer_->inputConfig_.stride;
}
void DebayerCpuThread::memcpyNextLine(const uint8_t *linePointers[])
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	if (!enableInputMemcpy_)
		return;

	memcpy(lineBuffers_[lineBufferIndex_].data(),
	       linePointers[patternHeight] - lineBufferPadding_,
	       lineBufferLength_);
	linePointers[patternHeight] = lineBuffers_[lineBufferIndex_].data() + lineBufferPadding_;

	lineBufferIndex_ = (lineBufferIndex_ + 1) % (patternHeight + 1);
}
void DebayerCpuThread::process(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	Rectangle &window = debayer_->window_;

	/* Adjust src to top left corner of the window */
	src += (window.y + yStart_) * debayer_->inputConfig_.stride +
	       window.x * debayer_->inputConfig_.bpp / 8;
	/* Adjust dst for yStart_ */
	dst += yStart_ * debayer_->outputConfig_.stride;

	if (debayer_->inputConfig_.patternSize.height == 2)
		process2(frame, src, dst);
	else
		process4(frame, src, dst);

	int ret = 0;
	if (debayer_->nv12Output_ && yStart_ < yEnd_) {
		const size_t stride = debayer_->nv12Stride_;
		uint8_t *y = debayer_->nv12Buffer_.data() + yStart_ * stride;
		uint8_t *uv = debayer_->nv12Buffer_.data() + window.height * stride + (yStart_ / 2) * stride;
		// Bayer-aligned bands own complete UV rows; reuse the existing workers.
		ret = colourToNv12(dst, debayer_->outputConfig_.stride,
				   y, stride, uv, stride, window.width, yEnd_ - yStart_,
				   debayer_->colourBoost_);
	}

	debayer_->workPendingMutex_.lock();
	if (ret)
		debayer_->conversionResult_ = ret;
	debayer_->workPending_ &= ~(1 << threadIndex_);
	debayer_->workPendingMutex_.unlock();
	debayer_->workPendingCv_.notify_one();
}
void DebayerCpuThread::process2(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	unsigned int outputStride = debayer_->outputConfig_.stride;
	unsigned int inputStride = debayer_->inputConfig_.stride;
	Rectangle &window = debayer_->window_;
	unsigned int yEnd = yEnd_;
	/* Holds [0] previous- [1] current- [2] next-line */
	const uint8_t *linePointers[3];

	/* [x] becomes [x - 1] after initial shiftLinePointers() call */
	if (window.y + yStart_) {
		linePointers[1] = src - inputStride; /* previous-line */
		linePointers[2] = src;
	} else {
		/* Top line, use the next line as prev line */
		linePointers[1] = src + inputStride;
		linePointers[2] = src;
	}

	if (window.y == 0 && yEnd_ == window.height) {
		/*
		 * Last 2 lines also need special handling.
		 * (And configure() ensures that yEnd >= 2.)
		 */
		yEnd -= 2;
	}

	setupInputMemcpy(linePointers);

	/*
	 * Note y is the line-number *inside* the window, since stats_' window
	 * is the stats window inside/relative to the debayer window. IOW for
	 * single thread rendering y goes from 0 to window.height.
	 */
	for (unsigned int y = yStart_; y < yEnd; y += 2) {
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, y, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;
	}

	if (window.y == 0 && yEnd_ == window.height) {
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, yEnd, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		/* next line may point outside of src, use prev. */
		linePointers[2] = linePointers[0];
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;
	}
}
void DebayerCpuThread::process4(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	unsigned int outputStride = debayer_->outputConfig_.stride;
	unsigned int inputStride = debayer_->inputConfig_.stride;

	/*
	 * This holds pointers to [0] 2-lines-up [1] 1-line-up [2] current-line
	 * [3] 1-line-down [4] 2-lines-down.
	 */
	const uint8_t *linePointers[5];

	/* [x] becomes [x - 1] after initial shiftLinePointers() call */
	linePointers[1] = src - 2 * inputStride;
	linePointers[2] = src - inputStride;
	linePointers[3] = src;
	linePointers[4] = src + inputStride;

	setupInputMemcpy(linePointers);

	/*
	 * Note y is the line-number *inside* the window, since stats_' window
	 * is the stats window inside/relative to the debayer window. IOW for
	 * single thread rendering y goes from 0 to window.height.
	 */
	for (unsigned int y = yStart_; y < yEnd_; y += 4) {
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, y, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine2(frame, y, linePointers, threadIndex_);
		debayer_->debayer2(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer3(dst, linePointers);
		src += inputStride;
		dst += outputStride;
	}
}

static Result run(unsigned width,unsigned height,unsigned count,unsigned patternHeight,unsigned top,
                  bool copy,unsigned mosaic,bool ccm,bool nv,bool alpha,bool boost) {
 DebayerCpu d;d.window_={width,height,4,int(top)};
 unsigned inStride=((width+8)*5/4+63)&~63u;
 d.inputConfig_={inStride,10,{4,patternHeight}};
 d.outputConfig_.stride=width*(alpha?4:3);d.nv12Output_=nv;d.nv12Stride_=(width+127)&~127u;
 d.colourBoost_=boost;d.ccm_=ccm;d.alpha_=alpha;d.rowPattern_=mosaic;
 d.stats_=std::make_unique<Stats>(height,width*5/4,patternHeight);
 std::vector<uint8_t> input(size_t(inStride)*(height+top+patternHeight));
 unsigned seed=123;for(auto &v:input){seed=seed*1664525+1013904223;v=seed>>24;}
 d.nv12Buffer_.resize(size_t(d.nv12Stride_)*(height+(height+1)/2),0xa5);
 std::vector<uint8_t> rgb(nv?size_t(d.outputConfig_.stride)*height:0);
 std::vector<uint8_t> output(nv?0:size_t(d.outputConfig_.stride)*height,0x73);
 std::vector<std::unique_ptr<DebayerCpuThread>> workers;
 unsigned lines=(height/count)&~(patternHeight-1),first=0;
 d.workPending_=(1u<<count)-1;
 for(unsigned i=0;i<count;i++) {
  auto t=std::make_unique<DebayerCpuThread>(&d,i,copy);
  unsigned last=i+1==count?height:first+lines;t->configure(first,last);first=last;
  workers.push_back(std::move(t));
 }
 std::vector<std::thread> threads;
 for(auto &t:workers)threads.emplace_back([&,ptr=t.get()]{ptr->process(7,input.data(),nv?rgb.data():output.data());});
 for(auto &t:threads)t.join();
 assert(d.workPending_==0);
 size_t rgbBytes=rgb.size();for(auto &t:workers)rgbBytes+=t->rgbRows_.size();
 return {nv?std::move(d.nv12Buffer_):std::move(output),std::move(d.stats_->data),d.conversionResult_,rgbBytes};
}

}

namespace Tiled {

struct Debayer { struct DebayerInputConfig { unsigned stride,bpp; struct {unsigned width,height;} patternSize; }; };
struct Stats {
 unsigned height,bytes,pattern; std::vector<uint64_t> data;
 Stats(unsigned h,unsigned n,unsigned p):height(h),bytes(n),pattern(p),data(h*8*2){}
 void record(unsigned y,const uint8_t *src[],unsigned thread,unsigned which) {
  assert(y<height&&thread<8);uint64_t value=123;
  for(unsigned r=0;r<=pattern;r++)for(unsigned x=0;x<bytes;x++)value=(value^src[r][x])*1099511628211ULL;
  data[(thread*height+y)*2+which]=value;
 }
 void processLine0(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,0);}
 void processLine2(uint32_t,unsigned y,const uint8_t *src[],unsigned t){record(y,src,t,1);}
};
struct DebayerCpu {
 struct CcmColumn{int16_t r,g,b;};
 std::array<CcmColumn,256> redCcm_,greenCcm_,blueCcm_;
 std::array<uint8_t,256> red_,green_,blue_,gammaLut_;
 Rectangle window_;
 Debayer::DebayerInputConfig inputConfig_;
 struct {unsigned stride;} outputConfig_;
 bool nv12Output_,colourBoost_,ccm_,alpha_;
 unsigned nv12Stride_,rowPattern_,workPending_;
 int conversionResult_=0;
 std::mutex workPendingMutex_; std::condition_variable workPendingCv_;
 std::vector<uint8_t> nv12Buffer_;
 std::unique_ptr<Stats> stats_;
 DebayerCpu() {
  for(unsigned i=0;i<256;i++) {
   redCcm_[i]={int16_t(i*3),int16_t(-int(i)/5),int16_t(i/7)};
   greenCcm_[i]={int16_t(-int(i)/4),int16_t(i*2),int16_t(-int(i)/6)};
   blueCcm_[i]={int16_t(i/9),int16_t(-int(i)/8),int16_t(i*2)};
   red_[i]=uint8_t(i*3);green_[i]=uint8_t(i*5);blue_[i]=uint8_t(i*7);gammaLut_[i]=uint8_t(i*17);
  }
 }
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_BGBG_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GRGR_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GBGB_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_RGRG_BGR888(uint8_t*,const uint8_t*[]);

 template<bool a,bool c> void row(unsigned pattern,uint8_t *dst,const uint8_t *src[]) {
  switch(pattern) {
   case 0:debayer10P_BGBG_BGR888<a,c>(dst,src);break;
   case 1:debayer10P_GRGR_BGR888<a,c>(dst,src);break;
   case 2:debayer10P_GBGB_BGR888<a,c>(dst,src);break;
   case 3:debayer10P_RGRG_BGR888<a,c>(dst,src);break;
  }
 }
 void dispatch(unsigned line,uint8_t *dst,const uint8_t *src[]) {
  unsigned pattern=rowPattern_^ (line&1);
  if(alpha_){if(ccm_)row<true,true>(pattern,dst,src);else row<true,false>(pattern,dst,src);}
  else {if(ccm_)row<false,true>(pattern,dst,src);else row<false,false>(pattern,dst,src);}
 }
 void debayer0(uint8_t*d,const uint8_t*s[]){dispatch(0,d,s);}
 void debayer1(uint8_t*d,const uint8_t*s[]){dispatch(1,d,s);}
 void debayer2(uint8_t*d,const uint8_t*s[]){dispatch(2,d,s);}
 void debayer3(uint8_t*d,const uint8_t*s[]){dispatch(3,d,s);}
};
struct DebayerCpuThread {
 DebayerCpu *debayer_;unsigned threadIndex_,yStart_,yEnd_,lineBufferLength_,lineBufferPadding_,lineBufferIndex_;
 static constexpr unsigned kMaxLineBuffers=5;
 std::vector<uint8_t> lineBuffers_[kMaxLineBuffers],rgbRows_;
 bool enableInputMemcpy_;
 DebayerCpuThread(DebayerCpu*d,unsigned i,bool copy):debayer_(d),threadIndex_(i),enableInputMemcpy_(copy){}
 void configure(unsigned,unsigned);
 void setupInputMemcpy(const uint8_t *[]);
 void shiftLinePointers(const uint8_t *[],const uint8_t *);
 void memcpyNextLine(const uint8_t *[]);
 void process(uint32_t,const uint8_t*,uint8_t*);
 int process2(uint32_t,const uint8_t*,uint8_t*);
 int process4(uint32_t,const uint8_t*,uint8_t*);
 int convertRows(unsigned,unsigned);
};
#define GAMMA(value) \
	*dst++ = gammaLut_[std::clamp(value, 0, static_cast<int>(gammaLut_.size()) - 1)]

#define STORE_PIXEL(b_, g_, r_)                         \
	if constexpr (ccmEnabled) {                     \
		const CcmColumn &blue = blueCcm_[b_];   \
		const CcmColumn &green = greenCcm_[g_]; \
		const CcmColumn &red = redCcm_[r_];     \
		GAMMA(blue.b + green.b + red.b);        \
		GAMMA(blue.g + green.g + red.g);        \
		GAMMA(blue.r + green.r + red.r);        \
	} else {                                        \
		*dst++ = blue_[b_];                     \
		*dst++ = green_[g_];                    \
		*dst++ = red_[r_];                      \
	}                                               \
	if constexpr (addAlphaByte)                     \
		*dst++ = 255;                           \
	x++;

/*
 * RGR
 * GBG
 * RGR
 */
#define BGGR_BGR888(p, n, div)                                                 \
	STORE_PIXEL(                                                           \
		curr[x] / (div),                                               \
		(prev[x] + curr[x - p] + curr[x + n] + next[x]) / (4 * (div)), \
		(prev[x - p] + prev[x + n] + next[x - p] + next[x + n]) / (4 * (div)))

/*
 * GBG
 * RGR
 * GBG
 */
#define GRBG_BGR888(p, n, div)                     \
	STORE_PIXEL(                               \
		(prev[x] + next[x]) / (2 * (div)), \
		curr[x] / (div),                   \
		(curr[x - p] + curr[x + n]) / (2 * (div)))

/*
 * GRG
 * BGB
 * GRG
 */
#define GBRG_BGR888(p, n, div)                             \
	STORE_PIXEL(                                       \
		(curr[x - p] + curr[x + n]) / (2 * (div)), \
		curr[x] / (div),                           \
		(prev[x] + next[x]) / (2 * (div)))

/*
 * BGB
 * GRG
 * BGB
 */
#define RGGB_BGR888(p, n, div)                                                         \
	STORE_PIXEL(                                                                   \
		(prev[x - p] + prev[x + n] + next[x - p] + next[x + n]) / (4 * (div)), \
		(prev[x] + curr[x - p] + curr[x + n] + next[x]) / (4 * (div)),         \
		curr[x] / (div))

template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_BGBG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	/*
	 * For the first pixel getting a pixel from the previous column uses
	 * x - 2 to skip the 5th byte with least-significant bits for 4 pixels.
	 * Same for last pixel (uses x + 2) and looking at the next column.
	 */
	for (int x = 0; x < widthInBytes;) {
		/* First pixel */
		BGGR_BGR888(2, 1, 1)
		/* Second pixel BGGR -> GBRG */
		GBRG_BGR888(1, 1, 1)
		/* Same thing for third and fourth pixels */
		BGGR_BGR888(1, 1, 1)
		GBRG_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_GRGR_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* First pixel */
		GRBG_BGR888(2, 1, 1)
		/* Second pixel GRBG -> RGGB */
		RGGB_BGR888(1, 1, 1)
		/* Same thing for third and fourth pixels */
		GRBG_BGR888(1, 1, 1)
		RGGB_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_GBGB_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* Even pixel */
		GBRG_BGR888(2, 1, 1)
		/* Odd pixel GBGR -> BGGR */
		BGGR_BGR888(1, 1, 1)
		/* Same thing for next 2 pixels */
		GBRG_BGR888(1, 1, 1)
		BGGR_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
template<bool addAlphaByte, bool ccmEnabled>
void DebayerCpu::debayer10P_RGRG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
{
	const int widthInBytes = window_.width * 5 / 4;
	const uint8_t *prev = src[0];
	const uint8_t *curr = src[1];
	const uint8_t *next = src[2];

	for (int x = 0; x < widthInBytes;) {
		/* Even pixel */
		RGGB_BGR888(2, 1, 1)
		/* Odd pixel RGGB -> GRBG */
		GRBG_BGR888(1, 1, 1)
		/* Same thing for next 2 pixels */
		RGGB_BGR888(1, 1, 1)
		GRBG_BGR888(1, 2, 1)
		/* Skip 5th src byte with 4 x 2 least-significant-bits */
		x++;
	}
}
void DebayerCpuThread::configure(unsigned int yStart, unsigned int yEnd)
{
	Debayer::DebayerInputConfig &inputConfig = debayer_->inputConfig_;

	yStart_ = yStart;
	yEnd_ = yEnd;
	rgbRows_.resize(debayer_->nv12Output_ && yStart < yEnd ?
		debayer_->outputConfig_.stride * inputConfig.patternSize.height : 0);
	rgbRows_.shrink_to_fit();

	/* pad with patternSize.Width on both left and right side */
	lineBufferPadding_ = inputConfig.patternSize.width * inputConfig.bpp / 8;
	lineBufferLength_ = debayer_->window_.width * inputConfig.bpp / 8 +
			    2 * lineBufferPadding_;

	if (enableInputMemcpy_) {
		for (unsigned int i = 0; i <= inputConfig.patternSize.height; i++)
			lineBuffers_[i].resize(lineBufferLength_);
	}
}
void DebayerCpuThread::setupInputMemcpy(const uint8_t *linePointers[])
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	if (!enableInputMemcpy_)
		return;

	for (unsigned int i = 0; i < patternHeight; i++) {
		memcpy(lineBuffers_[i].data(),
		       linePointers[i + 1] - lineBufferPadding_,
		       lineBufferLength_);
		linePointers[i + 1] = lineBuffers_[i].data() + lineBufferPadding_;
	}

	/* Point lineBufferIndex_ to first unused lineBuffer */
	lineBufferIndex_ = patternHeight;
}
void DebayerCpuThread::shiftLinePointers(const uint8_t *linePointers[], const uint8_t *src)
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	for (unsigned int i = 0; i < patternHeight; i++)
		linePointers[i] = linePointers[i + 1];

	linePointers[patternHeight] =
		src + (patternHeight / 2) * (int)debayer_->inputConfig_.stride;
}
void DebayerCpuThread::memcpyNextLine(const uint8_t *linePointers[])
{
	const unsigned int patternHeight = debayer_->inputConfig_.patternSize.height;

	if (!enableInputMemcpy_)
		return;

	memcpy(lineBuffers_[lineBufferIndex_].data(),
	       linePointers[patternHeight] - lineBufferPadding_,
	       lineBufferLength_);
	linePointers[patternHeight] = lineBuffers_[lineBufferIndex_].data() + lineBufferPadding_;

	lineBufferIndex_ = (lineBufferIndex_ + 1) % (patternHeight + 1);
}
void DebayerCpuThread::process(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	Rectangle &window = debayer_->window_;

	/* Adjust src to top left corner of the window */
	src += (window.y + yStart_) * debayer_->inputConfig_.stride +
	       window.x * debayer_->inputConfig_.bpp / 8;
	if (debayer_->nv12Output_)
		dst = rgbRows_.data();
	else
		dst += yStart_ * debayer_->outputConfig_.stride;

	const int ret = debayer_->inputConfig_.patternSize.height == 2 ?
		process2(frame, src, dst) : process4(frame, src, dst);

	debayer_->workPendingMutex_.lock();
	if (ret)
		debayer_->conversionResult_ = ret;
	debayer_->workPending_ &= ~(1 << threadIndex_);
	debayer_->workPendingMutex_.unlock();
	debayer_->workPendingCv_.notify_one();
}
int DebayerCpuThread::process2(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	unsigned int outputStride = debayer_->outputConfig_.stride;
	unsigned int inputStride = debayer_->inputConfig_.stride;
	Rectangle &window = debayer_->window_;
	unsigned int yEnd = yEnd_;
	/* Holds [0] previous- [1] current- [2] next-line */
	const uint8_t *linePointers[3];

	/* [x] becomes [x - 1] after initial shiftLinePointers() call */
	if (window.y + yStart_) {
		linePointers[1] = src - inputStride; /* previous-line */
		linePointers[2] = src;
	} else {
		/* Top line, use the next line as prev line */
		linePointers[1] = src + inputStride;
		linePointers[2] = src;
	}

	if (window.y == 0 && yEnd_ == window.height) {
		/*
		 * Last 2 lines also need special handling.
		 * (And configure() ensures that yEnd >= 2.)
		 */
		yEnd -= 2;
	}

	setupInputMemcpy(linePointers);

	/*
	 * Note y is the line-number *inside* the window, since stats_' window
	 * is the stats window inside/relative to the debayer window. IOW for
	 * single thread rendering y goes from 0 to window.height.
	 */
	for (unsigned int y = yStart_; y < yEnd; y += 2) {
		if (debayer_->nv12Output_) dst = rgbRows_.data();
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, y, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;
		int ret = convertRows(y, 2);
		if (ret) return ret;
	}

	if (window.y == 0 && yEnd_ == window.height) {
		if (debayer_->nv12Output_) dst = rgbRows_.data();
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, yEnd, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		/* next line may point outside of src, use prev. */
		linePointers[2] = linePointers[0];
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;
		return convertRows(yEnd, 2);
	}
	return 0;
}
int DebayerCpuThread::process4(uint32_t frame, const uint8_t *src, uint8_t *dst)
{
	unsigned int outputStride = debayer_->outputConfig_.stride;
	unsigned int inputStride = debayer_->inputConfig_.stride;

	/*
	 * This holds pointers to [0] 2-lines-up [1] 1-line-up [2] current-line
	 * [3] 1-line-down [4] 2-lines-down.
	 */
	const uint8_t *linePointers[5];

	/* [x] becomes [x - 1] after initial shiftLinePointers() call */
	linePointers[1] = src - 2 * inputStride;
	linePointers[2] = src - inputStride;
	linePointers[3] = src;
	linePointers[4] = src + inputStride;

	setupInputMemcpy(linePointers);

	/*
	 * Note y is the line-number *inside* the window, since stats_' window
	 * is the stats window inside/relative to the debayer window. IOW for
	 * single thread rendering y goes from 0 to window.height.
	 */
	for (unsigned int y = yStart_; y < yEnd_; y += 4) {
		if (debayer_->nv12Output_) dst = rgbRows_.data();
		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine0(frame, y, linePointers, threadIndex_);
		debayer_->debayer0(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer1(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->stats_->processLine2(frame, y, linePointers, threadIndex_);
		debayer_->debayer2(dst, linePointers);
		src += inputStride;
		dst += outputStride;

		shiftLinePointers(linePointers, src);
		memcpyNextLine(linePointers);
		debayer_->debayer3(dst, linePointers);
		src += inputStride;
		dst += outputStride;
		int ret = convertRows(y, 4);
		if (ret) return ret;
	}
	return 0;
}
int DebayerCpuThread::convertRows(unsigned int first, unsigned int count)
{
	if (!debayer_->nv12Output_)
		return 0;
	const size_t stride = debayer_->nv12Stride_;
	uint8_t *y = debayer_->nv12Buffer_.data() + first * stride;
	uint8_t *uv = debayer_->nv12Buffer_.data() + debayer_->window_.height * stride + (first / 2) * stride;
	return colourToNv12(rgbRows_.data(), debayer_->outputConfig_.stride,
			    y, stride, uv, stride, debayer_->window_.width, count,
			    debayer_->colourBoost_);
}

static Result run(unsigned width,unsigned height,unsigned count,unsigned patternHeight,unsigned top,
                  bool copy,unsigned mosaic,bool ccm,bool nv,bool alpha,bool boost) {
 DebayerCpu d;d.window_={width,height,4,int(top)};
 unsigned inStride=((width+8)*5/4+63)&~63u;
 d.inputConfig_={inStride,10,{4,patternHeight}};
 d.outputConfig_.stride=width*(alpha?4:3);d.nv12Output_=nv;d.nv12Stride_=(width+127)&~127u;
 d.colourBoost_=boost;d.ccm_=ccm;d.alpha_=alpha;d.rowPattern_=mosaic;
 d.stats_=std::make_unique<Stats>(height,width*5/4,patternHeight);
 std::vector<uint8_t> input(size_t(inStride)*(height+top+patternHeight));
 unsigned seed=123;for(auto &v:input){seed=seed*1664525+1013904223;v=seed>>24;}
 d.nv12Buffer_.resize(size_t(d.nv12Stride_)*(height+(height+1)/2),0xa5);
 std::vector<uint8_t> rgb(nv?0:0);
 std::vector<uint8_t> output(nv?0:size_t(d.outputConfig_.stride)*height,0x73);
 std::vector<std::unique_ptr<DebayerCpuThread>> workers;
 unsigned lines=(height/count)&~(patternHeight-1),first=0;
 d.workPending_=(1u<<count)-1;
 for(unsigned i=0;i<count;i++) {
  auto t=std::make_unique<DebayerCpuThread>(&d,i,copy);
  unsigned last=i+1==count?height:first+lines;t->configure(first,last);first=last;
  workers.push_back(std::move(t));
 }
 std::vector<std::thread> threads;
 for(auto &t:workers)threads.emplace_back([&,ptr=t.get()]{ptr->process(7,input.data(),nv?rgb.data():output.data());});
 for(auto &t:threads)t.join();
 assert(d.workPending_==0);
 size_t rgbBytes=rgb.size();for(auto &t:workers)rgbBytes+=t->rgbRows_.size();
 return {nv?std::move(d.nv12Buffer_):std::move(output),std::move(d.stats_->data),d.conversionResult_,rgbBytes};
}

}

static size_t scratchSize(unsigned w,unsigned h,unsigned pitch,bool enabled) {
 struct {struct {unsigned width,height;} size;} outputCfg{{w,h}};
 struct {unsigned stride;} outputConfig_{w*4};
 unsigned nv12Stride_=pitch;bool lumaDenoise_=enabled;
 struct {size_t size=0;void resize(size_t n){size=n;}} lumaBuffer_;
		const size_t lumaSize = size_t(nv12Stride_) * outputCfg.size.height;
		const size_t smallLuma = size_t((outputCfg.size.width + 1) / 2) * ((outputCfg.size.height + 1) / 2);
		lumaBuffer_.resize(lumaDenoise_ ? std::min(size_t(outputConfig_.stride) * outputCfg.size.height, lumaSize + smallLuma) : 0);
 return lumaBuffer_.size;
}
static void checkAllocation() {
 for(unsigned w:{4u,8u,28u,64u,1272u,1280u,2552u,4152u})for(unsigned h:{2u,8u,12u,3120u}) {
  const size_t old=size_t(w)*4*h,pitch=(w+127)&~127u;
  const size_t needed=pitch*h+size_t((w+1)/2)*((h+1)/2);
  const size_t next=scratchSize(w,h,pitch,true);
  assert(next<=old&&next==std::min(old,needed));
  assert((old>=needed)==(next>=needed));
  assert(scratchSize(w,h,pitch,false)==0);
 }
}

static unsigned cases=0;
static void check(unsigned w,unsigned h,unsigned threads,unsigned pattern,unsigned top,bool copy,unsigned mosaic,bool ccm,bool nv,bool alpha,bool boost) {
 auto a=Control::run(w,h,threads,pattern,top,copy,mosaic,ccm,nv,alpha,boost);
 auto b=Tiled::run(w,h,threads,pattern,top,copy,mosaic,ccm,nv,alpha,boost);
 assert(a.error==b.error);
 assert(a.output==b.output);
 if(!injectError)assert(a.stats==b.stats);
 if(nv)assert(b.rgbBytes<=size_t(w)*4*pattern*threads);
 cases++;
}
int main(){
 checkAllocation();
 for(unsigned ph:{2u,4u})for(unsigned top:{0u,2u})for(unsigned h:{2u,8u,12u}) {
  if(h%ph||(ph==4&&top==0))continue;
  for(unsigned w:{4u,8u,28u,64u,1272u,4152u})for(unsigned threads:{1u,4u,8u})for(bool copy:{false,true})
   for(unsigned mosaic:{0u,1u,2u,3u})for(bool ccm:{false,true})for(bool boost:{false,true})
    check(w,h,threads,ph,top,copy,mosaic,ccm,true,true,boost);
 }
 for(bool copy:{false,true})for(unsigned ph:{2u,4u})for(bool alpha:{false,true})
  check(64,16,4,ph,2,copy,2,true,false,alpha,true);
 for(unsigned ph:{2u,4u})check(8,3120,8,ph,2,true,1,false,true,true,false);
 injectError=true;
 for(unsigned ph:{2u,4u})check(64,16,8,ph,2,true,1,true,true,true,true);
 printf("%u old/new worker, RAW10 mosaic, CCM, copy, statistics, edge, UV, RGB output and error cases passed\n",cases);
}
