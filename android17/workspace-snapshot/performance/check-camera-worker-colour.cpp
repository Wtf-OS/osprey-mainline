#include <algorithm>
#include <array>
#include <cassert>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <thread>
#include <sys/mman.h>
#include <unistd.h>
#include <dlfcn.h>
#include <arm_neon.h>
#include <libyuv/convert_from_argb.h>
#include <libyuv/planar_functions.h>
#include <libyuv/cpu_id.h>
static int colourOld(uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
			uint8_t *uv, int uvStride, int width, int height, bool colourBoost)
{
	if (!rgb || !y || !uv || width <= 0 || height <= 0)
		return -EINVAL;
	if (!colourBoost)
		return libyuv::ARGBToNV12(rgb, rgbStride, y, yStride, uv, uvStride, width, height);

	// shortcut: saturation is uncalibrated; replace after sensor CCM measurements.
	static constexpr int8_t matrix[] = {
		74, -7, -3, 0, -1, 69, -4, 0,
		-1, -7, 72, 0, 0, 0, 0, 64,
	};
	// Keep corrected RGB rows hot instead of rereading a full intermediate image.
	for (int row = 0; row < height; row += 2) {
		uint8_t *source = rgb + size_t(row) * rgbStride;
		const int rows = std::min(2, height - row);
		int ret = libyuv::ARGBColorMatrix(source, rgbStride, source, rgbStride,
						matrix, width, rows);
		if (ret)
			return ret;
		ret = libyuv::ARGBToNV12(source, rgbStride, y + size_t(row) * yStride, yStride,
					uv + size_t(row / 2) * uvStride, uvStride, width, rows);
		if (ret)
			return ret;
	}
	return 0;
}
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

static int colourWhole(uint8_t *rgb, int rgbStride, uint8_t *y, int yStride,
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

struct TestDebayer {
 bool nv12Output_=true,colourBoost_;
 int conversionResult_=0;
 unsigned workPending_=0;
 int nv12Stride_;
 struct {int stride;} outputConfig_;
 struct {int width,height;} window_;
 std::vector<uint8_t> nv12Buffer_;
};
static int band(TestDebayer *debayer_,uint8_t *dst,unsigned yStart_,unsigned yEnd_) {
 auto &window=debayer_->window_;
	int ret = 0;
	if (debayer_->nv12Output_ && yStart_ < yEnd_) {
		const size_t stride = debayer_->nv12Stride_;
		uint8_t *y = debayer_->nv12Buffer_.data() + yStart_ * stride;
		uint8_t *uv = debayer_->nv12Buffer_.data() + window.height * stride + (yStart_ / 2) * stride;
		// Bayer-aligned bands own complete UV rows; reuse the existing workers.
		ret = colourWhole(dst, debayer_->outputConfig_.stride,
				   y, stride, uv, stride, window.width, yEnd_ - yStart_,
				   debayer_->colourBoost_);
	}

 return ret;
}
static void finish(TestDebayer *debayer_,int ret,unsigned threadIndex_) {

	if (ret)
		debayer_->conversionResult_ = ret;
	debayer_->workPending_ &= ~(1 << threadIndex_);
}
static void checkCompletion() {
 TestDebayer d;d.colourBoost_=true;d.nv12Stride_=16;d.outputConfig_.stride=32;d.window_={8,2};
 d.nv12Buffer_.resize(48);
 assert(band(&d,nullptr,0,2)==-EINVAL);
 assert(band(&d,nullptr,0,0)==0);
 d.nv12Output_=false;assert(band(&d,nullptr,0,2)==0);
 for(bool failFirst:{false,true}) {
  d.workPending_=3;d.conversionResult_=0;
  finish(&d,failFirst?-EINVAL:0,0);
  finish(&d,failFirst?0:-EINVAL,1);
  assert(d.workPending_==0&&d.conversionResult_==-EINVAL);
 }
 d.workPending_=1;d.conversionResult_=0;finish(&d,0,0);
 assert(d.workPending_==0&&d.conversionResult_==0);
}
static unsigned threadCount=1,patternHeight=2;
static int colourNew(uint8_t *rgb,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 if(!rgb||!y||!uv||w<=0||h<=0) return colourWhole(rgb,rs,y,ys,uv,us,w,h,boost);
 const int stride=std::max(ys,us);
 TestDebayer d;d.colourBoost_=boost;d.nv12Stride_=stride;d.outputConfig_.stride=rs;d.window_={w,h};
 d.nv12Buffer_.resize(size_t(stride)*(h+(h+1)/2));
 for(int row=0;row<h;row++)memcpy(d.nv12Buffer_.data()+size_t(row)*stride,y+size_t(row)*ys,ys);
 for(int row=0;row<(h+1)/2;row++)memcpy(d.nv12Buffer_.data()+size_t(h+row)*stride,uv+size_t(row)*us,us);
 const unsigned lines=(h/threadCount)&~(patternHeight-1);
 std::vector<int> results(threadCount,0);std::vector<std::thread> workers;
 for(unsigned i=0;i<threadCount;i++) {
  unsigned first=i*lines,last=i+1==threadCount?h:first+lines;
  workers.emplace_back([&,i,first,last]{results[i]=band(&d,rgb+size_t(first)*rs,first,last);});
 }
 for(auto &t:workers)t.join();
 for(int row=0;row<h;row++)memcpy(y+size_t(row)*ys,d.nv12Buffer_.data()+size_t(row)*stride,ys);
 for(int row=0;row<(h+1)/2;row++)memcpy(uv+size_t(row)*us,d.nv12Buffer_.data()+size_t(h+row)*stride,us);
 for(int ret:results)if(ret)return ret;
 return 0;
}

struct Guarded {
 uint8_t *base,*data;size_t size,total;
 explicit Guarded(size_t n):size(n) {
  size_t page=sysconf(_SC_PAGESIZE),rounded=(n+page-1)/page*page;total=rounded+2*page;
  base=(uint8_t*)mmap(nullptr,total,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);
  assert(base!=MAP_FAILED);assert(!mprotect(base,page,PROT_NONE));assert(!mprotect(base+page+rounded,page,PROT_NONE));data=base+page+rounded-n;
 }
 ~Guarded(){munmap(base,total);}
};
static unsigned seed=123;
static void same(const char *name,const Guarded &a,const Guarded &b,int w,int h) {
 if(memcmp(a.data,b.data,a.size)) {
  for(size_t i=0;i<a.size;i++)if(a.data[i]!=b.data[i]){fprintf(stderr,"%s w%d h%d byte%zu old%u new%u\n",name,w,h,i,a.data[i],b.data[i]);break;}
  assert(false);
 }
}
static void compare(int w,int h,int pad,int offset,bool boost,int pattern) {
 int rs=w*4+pad,ys=w+pad,us=((w+1)/2)*2+pad;
 Guarded a(size_t(rs)*h+offset),b(a.size),y0(size_t(ys)*h+offset),y1(y0.size),u0(size_t(us)*((h+1)/2)+offset),u1(u0.size);
 for(size_t i=0;i<a.size;i++){seed=seed*1664525+1013904223;a.data[i]=pattern==0?seed>>24:pattern==1?255:pattern==2?0:uint8_t((i/4)%4?255:0);}
 memcpy(b.data,a.data,a.size);std::vector<uint8_t> original(b.data,b.data+b.size);memset(y0.data,0xa5,y0.size);memset(y1.data,0xa5,y1.size);memset(u0.data,0xc3,u0.size);memset(u1.data,0xc3,u1.size);
 int r0=colourOld(a.data+offset,rs,y0.data+offset,ys,u0.data+offset,us,w,h,boost);
 int r1=colourNew(b.data+offset,rs,y1.data+offset,ys,u1.data+offset,us,w,h,boost);
 assert(r0==0&&r1==0);if(boost&&!(w&7)){assert(!memcmp(b.data,original.data(),b.size));}else{same("RGB",a,b,w,h);}same("Y",y0,y1,w,h);same("UV",u0,u1,w,h);
}
int main(){
 Dl_info info{};assert(dladdr((void*)&libyuv::ARGBToNV12,&info));printf("Reference libyuv: %s; NEON=%d\n",info.dli_fname,libyuv::TestCpuFlag(libyuv::kCpuHasNEON));fflush(stdout);
 checkCompletion(); unsigned cases=0; for(threadCount=1;threadCount<=8;threadCount++) for(unsigned pattern: {2u,4u}) { patternHeight=pattern;
 for(int w:{1,2,3,7,8,15,16,24,40,64,1272,1280,2552,4152})
  for(int h:{1,2,3,7})for(int pattern:{0,1,2,3})for(bool boost:{false,true}) {compare(w,h,13,1,boost,pattern);cases++;}
 for(int w:{8,16,1272,1280,4152}){compare(w,3,0,0,true,0);cases++;}
 for(int w:{1272,1280}){compare(w,720,16,7,true,0);cases++;}
 } assert(colourNew(nullptr,0,nullptr,0,nullptr,0,0,0,true)==-EINVAL);
 printf("%u exact Y/UV, input preservation and guarded-buffer cases passed\n",cases);fflush(stdout);
}
