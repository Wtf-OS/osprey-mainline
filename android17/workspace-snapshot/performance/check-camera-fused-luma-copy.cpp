
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstring>
#include <cstdio>
#include <optional>
#include <span>
#include <vector>
#include <utility>
#include <libyuv.h>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
struct Quiet {template<class T>Quiet&operator<<(const T&){return *this;}};
#define LOG(a,b) Quiet{}
namespace controls {enum{ScalerCrop};namespace draft{enum{NoiseReductionModeOff=0,NoiseReductionModeFast=1,NoiseReductionModeHighQuality=2};}}
struct Rectangle{int x=0,y=0;unsigned width,height;Rectangle(int x,int y,unsigned w,unsigned h):x(x),y(y),width(w),height(h){};bool operator==(const Rectangle&)const=default;Rectangle boundedTo(const Rectangle&)const{return *this;}};
struct Request {struct Controls {Rectangle r;std::optional<Rectangle>get(int){return r;}} c;Controls&controls(){return c;}};
struct Output {Request r;Request*request(){return &r;}};
struct FrameMetadata {enum{FrameError=1};int status=0;};
struct Case {unsigned width,height;bool chroma,luma;int mode;bool zoom,two,missing=false;int conversion=0;};
static void smoothLumaRow(uint8_t *original, const uint8_t *smooth, size_t width)
{
	size_t col = 0;
#if defined(__ARM_NEON)
	for (; col + 16 <= width; col += 16) {
		const uint8x16_t source = vld1q_u8(original + col);
		const uint8x16_t filtered = vld1q_u8(smooth + col);
		const uint8x16_t mask = vcleq_u8(vabdq_u8(source, filtered), vdupq_n_u8(8));
		vst1q_u8(original + col, vbslq_u8(mask, filtered, source));
	}
#endif
	for (; col < width; ++col)
		if (std::abs(int(original[col]) - smooth[col]) <= 8)
			original[col] = smooth[col];
}
static void smoothLumaRow(uint8_t *destination, const uint8_t *original, const uint8_t *smooth, size_t width)
{
	size_t col = 0;
#if defined(__ARM_NEON)
	for (; col + 16 <= width; col += 16) {
		const uint8x16_t source = vld1q_u8(original + col);
		const uint8x16_t filtered = vld1q_u8(smooth + col);
		const uint8x16_t mask = vcleq_u8(vabdq_u8(source, filtered), vdupq_n_u8(8));
		vst1q_u8(destination + col, vbslq_u8(mask, filtered, source));
	}
#endif
	for (; col < width; ++col)
		destination[col] = std::abs(int(original[col]) - smooth[col]) <= 8 ? smooth[col] : original[col];
}
std::pair<std::vector<uint8_t>,int> baseline(Case c){

 const unsigned nv12Stride_=(c.width+31)&~31U;const size_t ySize=size_t(nv12Stride_)*c.height,uvSize=size_t(nv12Stride_)*((c.height+1)/2);
 struct{unsigned width,height;}window_{c.width,c.height};const bool chromaDenoise_=c.chroma,lumaDenoise_=c.luma;const int noiseMode=c.mode,conversionResult=c.conversion;
 std::vector<uint8_t>nv12Buffer_(ySize+uvSize),chromaBuffer_(((c.width/2+1)/2)*((c.height+3)/4)*2),lumaBuffer_(c.missing?0:size_t((c.width+1)/2)*((c.height+1)/2)+ySize),destination(ySize+uvSize+16,0x5a);
 uint32_t rng=123;for(auto &v:nv12Buffer_){rng=rng*1664525+1013904223;v=rng>>24;}
 std::vector<std::span<uint8_t>>planes;if(c.two)planes={std::span(destination).subspan(8,ySize),std::span(destination).subspan(8+ySize,uvSize)};else planes={std::span(destination).subspan(8,ySize+uvSize)};
 Output target{{{Rectangle(0,0,c.zoom?c.width/2:c.width,c.zoom?c.height/2:c.height)}}};Output*output=&target;FrameMetadata metadata;
			// Filter cached memory; DMA output is written once and never read back.
			uint8_t *y = nv12Buffer_.data();
			uint8_t *uv = y + ySize;
			// ARGBToNV12 overwrites active pixels; initialize only row padding.
			if (nv12Stride_ > window_.width)
				for (unsigned int row = 0; row < window_.height; ++row)
					std::fill(y + row * nv12Stride_ + window_.width,
						  y + (row + 1) * nv12Stride_, 16);
			const unsigned int uvWidth = ((window_.width + 1) / 2) * 2;
			if (nv12Stride_ > uvWidth)
				for (unsigned int row = 0; row < (window_.height + 1) / 2; ++row)
					std::fill(uv + row * nv12Stride_ + uvWidth,
						  uv + (row + 1) * nv12Stride_, 128);
			/* DRM XRGB8888 stores B,G,R,X bytes, matching libyuv ARGB. */
			int ret = conversionResult;
			if (ret)
				metadata.status = FrameMetadata::FrameError;
			else if (chromaDenoise_ && noiseMode != controls::draft::NoiseReductionModeOff) {
				// libyuv's NEON filter smooths chroma; luminance stays untouched.
				const int width = window_.width / 2;
				const int height = (window_.height + 1) / 2;
				const int halfWidth = (width + 1) / 2;
				const int halfHeight = (height + 1) / 2;
				uint8_t *smooth = chromaBuffer_.data();
				ret = libyuv::UVScale(uv, nv12Stride_, width, height,
							 smooth, halfWidth * 2, halfWidth, halfHeight,
							 libyuv::kFilterBox);
				if (!ret)
					ret = libyuv::UVScale(smooth, halfWidth * 2, halfWidth, halfHeight,
							     uv, nv12Stride_, width, height,
							     libyuv::kFilterBilinear);
				if (ret)
					metadata.status = FrameMetadata::FrameError;
			}
			if (metadata.status != FrameMetadata::FrameError && lumaDenoise_ && noiseMode == controls::draft::NoiseReductionModeHighQuality) {
				const int width = window_.width, height = window_.height;
				const int halfWidth = (width + 1) / 2, halfHeight = (height + 1) / 2;
				const size_t smallSize = halfWidth * halfHeight;
				if (lumaBuffer_.size() >= smallSize + ySize) {
					uint8_t *original = y;
					uint8_t *small = lumaBuffer_.data(), *smooth = small + smallSize;
					ret = libyuv::ScalePlane(original, nv12Stride_, width, height,
								 small, halfWidth, halfWidth, halfHeight, libyuv::kFilterBox);
					if (!ret)
						ret = libyuv::ScalePlane(small, halfWidth, halfWidth, halfHeight,
									 smooth, nv12Stride_, width, height, libyuv::kFilterBilinear);
					if (ret) {
						metadata.status = FrameMetadata::FrameError;
					} else {
						// Smooth small fluctuations, preserve stronger text/edge contrast.
						for (int row = 0; row < height; ++row) {
							smoothLumaRow(original + row * nv12Stride_,
								      smooth + row * nv12Stride_, width);
						}
					}
				}
			}
			if (metadata.status != FrameMetadata::FrameError) {
				uint8_t *dstY = planes[0].data();
				uint8_t *dstUV = planes.size() == 1 ? dstY + ySize : planes[1].data();
				const Rectangle full(0, 0, window_.width, window_.height);
				Rectangle crop = output->request() ?
					output->request()->controls().get(controls::ScalerCrop).value_or(full) : full;
				crop = crop.boundedTo(full);
				if (window_.width * window_.height > 8000000)
					LOG(Debayer, Info) << "Photo rendered crop=" << crop << " full=" << full;
				crop.x &= ~1; crop.y &= ~1;
				crop.width &= ~1U; crop.height &= ~1U;
				if (crop.width < 2 || crop.height < 2) {
					metadata.status = FrameMetadata::FrameError;
				} else if (crop != full) {
					ret = libyuv::NV12Scale(y + crop.y * nv12Stride_ + crop.x, nv12Stride_,
						uv + (crop.y / 2) * nv12Stride_ + crop.x, nv12Stride_,
						crop.width, crop.height, dstY, nv12Stride_, dstUV, nv12Stride_,
						window_.width, window_.height, libyuv::kFilterBilinear);
					if (ret) metadata.status = FrameMetadata::FrameError;
				} else {
					memcpy(dstY, y, ySize);
					memcpy(dstUV, uv, uvSize);
				}
			}
return {destination,metadata.status};
}

std::pair<std::vector<uint8_t>,int> candidate(Case c){

 const unsigned nv12Stride_=(c.width+31)&~31U;const size_t ySize=size_t(nv12Stride_)*c.height,uvSize=size_t(nv12Stride_)*((c.height+1)/2);
 struct{unsigned width,height;}window_{c.width,c.height};const bool chromaDenoise_=c.chroma,lumaDenoise_=c.luma;const int noiseMode=c.mode,conversionResult=c.conversion;
 std::vector<uint8_t>nv12Buffer_(ySize+uvSize),chromaBuffer_(((c.width/2+1)/2)*((c.height+3)/4)*2),lumaBuffer_(c.missing?0:size_t((c.width+1)/2)*((c.height+1)/2)+ySize),destination(ySize+uvSize+16,0x5a);
 uint32_t rng=123;for(auto &v:nv12Buffer_){rng=rng*1664525+1013904223;v=rng>>24;}
 std::vector<std::span<uint8_t>>planes;if(c.two)planes={std::span(destination).subspan(8,ySize),std::span(destination).subspan(8+ySize,uvSize)};else planes={std::span(destination).subspan(8,ySize+uvSize)};
 Output target{{{Rectangle(0,0,c.zoom?c.width/2:c.width,c.zoom?c.height/2:c.height)}}};Output*output=&target;FrameMetadata metadata;
			const Rectangle full(0, 0, window_.width, window_.height);
			Rectangle crop = output->request() ?
				output->request()->controls().get(controls::ScalerCrop).value_or(full) : full;
			crop = crop.boundedTo(full);
			bool lumaCopied = false;
			// Filter cached memory; DMA output is written once and never read back.
			uint8_t *y = nv12Buffer_.data();
			uint8_t *uv = y + ySize;
			// ARGBToNV12 overwrites active pixels; initialize only row padding.
			if (nv12Stride_ > window_.width)
				for (unsigned int row = 0; row < window_.height; ++row)
					std::fill(y + row * nv12Stride_ + window_.width,
						  y + (row + 1) * nv12Stride_, 16);
			const unsigned int uvWidth = ((window_.width + 1) / 2) * 2;
			if (nv12Stride_ > uvWidth)
				for (unsigned int row = 0; row < (window_.height + 1) / 2; ++row)
					std::fill(uv + row * nv12Stride_ + uvWidth,
						  uv + (row + 1) * nv12Stride_, 128);
			/* DRM XRGB8888 stores B,G,R,X bytes, matching libyuv ARGB. */
			int ret = conversionResult;
			if (ret)
				metadata.status = FrameMetadata::FrameError;
			else if (chromaDenoise_ && noiseMode != controls::draft::NoiseReductionModeOff) {
				// libyuv's NEON filter smooths chroma; luminance stays untouched.
				const int width = window_.width / 2;
				const int height = (window_.height + 1) / 2;
				const int halfWidth = (width + 1) / 2;
				const int halfHeight = (height + 1) / 2;
				uint8_t *smooth = chromaBuffer_.data();
				ret = libyuv::UVScale(uv, nv12Stride_, width, height,
							 smooth, halfWidth * 2, halfWidth, halfHeight,
							 libyuv::kFilterBox);
				if (!ret)
					ret = libyuv::UVScale(smooth, halfWidth * 2, halfWidth, halfHeight,
							     uv, nv12Stride_, width, height,
							     libyuv::kFilterBilinear);
				if (ret)
					metadata.status = FrameMetadata::FrameError;
			}
			if (metadata.status != FrameMetadata::FrameError && lumaDenoise_ && noiseMode == controls::draft::NoiseReductionModeHighQuality) {
				const int width = window_.width, height = window_.height;
				const int halfWidth = (width + 1) / 2, halfHeight = (height + 1) / 2;
				const size_t smallSize = halfWidth * halfHeight;
				if (lumaBuffer_.size() >= smallSize + ySize) {
					uint8_t *original = y;
					uint8_t *small = lumaBuffer_.data(), *smooth = small + smallSize;
					ret = libyuv::ScalePlane(original, nv12Stride_, width, height,
								 small, halfWidth, halfWidth, halfHeight, libyuv::kFilterBox);
					if (!ret)
						ret = libyuv::ScalePlane(small, halfWidth, halfWidth, halfHeight,
									 smooth, nv12Stride_, width, height, libyuv::kFilterBilinear);
					if (ret) {
						metadata.status = FrameMetadata::FrameError;
					} else {
						// Full-frame capture can filter directly into the final Y plane.
						const bool copyLuma = crop == full && !(width & 1) && !(height & 1);
						uint8_t *target = copyLuma ? planes[0].data() : original;
						for (int row = 0; row < height; ++row) {
							const size_t offset = row * nv12Stride_;
							smoothLumaRow(target + offset, original + offset,
								      smooth + offset, width);
							if (copyLuma && nv12Stride_ > unsigned(width))
								memcpy(target + offset + width, original + offset + width, nv12Stride_ - width);
						}
						lumaCopied = copyLuma;
					}
				}
			}
			if (metadata.status != FrameMetadata::FrameError) {
				uint8_t *dstY = planes[0].data();
				uint8_t *dstUV = planes.size() == 1 ? dstY + ySize : planes[1].data();
				if (window_.width * window_.height > 8000000)
					LOG(Debayer, Info) << "Photo rendered crop=" << crop << " full=" << full;
				crop.x &= ~1; crop.y &= ~1;
				crop.width &= ~1U; crop.height &= ~1U;
				if (crop.width < 2 || crop.height < 2) {
					metadata.status = FrameMetadata::FrameError;
				} else if (crop != full) {
					ret = libyuv::NV12Scale(y + crop.y * nv12Stride_ + crop.x, nv12Stride_,
						uv + (crop.y / 2) * nv12Stride_ + crop.x, nv12Stride_,
						crop.width, crop.height, dstY, nv12Stride_, dstUV, nv12Stride_,
						window_.width, window_.height, libyuv::kFilterBilinear);
					if (ret) metadata.status = FrameMetadata::FrameError;
				} else {
					if (!lumaCopied) memcpy(dstY, y, ySize);
					memcpy(dstUV, uv, uvSize);
				}
			}
return {destination,metadata.status};
}

int main(){unsigned count=0;for(auto size:std::vector<std::pair<unsigned,unsigned>>{{2,2},{6,5},{18,10},{128,72},{2552,1920},{4152,3120}}) {
 for(bool chroma:{false,true})for(bool luma:{false,true})for(int mode:{0,1,2})for(bool zoom:{false,true})for(bool two:{false,true}){
  Case c{size.first,size.second,chroma,luma,mode,zoom,two};assert(baseline(c)==candidate(c));++count;
 }
 }
 for(bool missing:{false,true})for(int conversion:{0,-5})for(bool zoom:{false,true}){Case c{128,72,true,true,2,zoom,true,missing,conversion};assert(baseline(c)==candidate(c));++count;}
 printf("%u production old/new NV12 cases: modes, filters, zoom, odd sizes, padding, planes, missing scratch and conversion errors passed\n",count);
}
