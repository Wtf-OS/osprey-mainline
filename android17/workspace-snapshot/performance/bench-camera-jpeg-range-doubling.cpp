
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#include <arm_neon.h>
#ifndef __ARM_NEON
#error ARM NEON must be enabled for this test
#endif
constexpr uint8_t expandJpegLuma(uint8_t sample)
{
	return std::clamp(((int(sample) - 16) * 298 + 128) >> 8, 0, 255);
}

constexpr uint8_t expandJpegChroma(uint8_t sample)
{
	return std::clamp((int(sample) * 292 - 4480) >> 8, 0, 255);
}


__attribute__((noinline)) void expandJpegRowOld(const uint8_t *source, uint8_t *destination,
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

__attribute__((noinline)) void expandJpegRow(const uint8_t *source, uint8_t *destination,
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


int main() {
    const size_t page=sysconf(_SC_PAGESIZE), length=page*3;
    auto *a=static_cast<uint8_t *>(mmap(nullptr,length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
    auto *b=static_cast<uint8_t *>(mmap(nullptr,length,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
    assert(a!=MAP_FAILED && b!=MAP_FAILED);
    assert(mprotect(a+page*2,page,PROT_NONE)==0 && mprotect(b+page*2,page,PROT_NONE)==0);
    std::vector<unsigned> widths;
    for(unsigned i=1;i<=65;++i) widths.push_back(i);
    widths.push_back(4152);
    for(unsigned width:widths) for(bool chroma:{false,true}) for(unsigned seed=0;seed<256;++seed) {
        auto *src=a+page*2-width,*dst=b+page*2-width;
        for(unsigned x=0;x<width;++x) src[x]=uint8_t(x+seed);
        expandJpegRow(src,dst,width,chroma);
        for(unsigned x=0;x<width;++x) assert(dst[x]==(chroma?expandJpegChroma(src[x]):expandJpegLuma(src[x])));
        expandJpegRow(src,src,width,chroma);
        for(unsigned x=0;x<width;++x) assert(src[x]==dst[x]);
    }
    munmap(a,length);munmap(b,length);

    for(bool chroma:{false,true}) {
      const unsigned width=chroma?2076:4152,height=chroma?1560:3120;
      std::vector<uint8_t> src(width*height),old(src.size()),next(src.size());
      for(size_t x=0;x<src.size();++x)src[x]=uint8_t(x);
      for(int iteration=0;iteration<12;++iteration) {
        long long timing[2];
        for(int order=0;order<2;++order) {
          const int variant=(iteration+order)%2;
          auto fn=variant?expandJpegRow:expandJpegRowOld;
          auto &dst=variant?next:old;
          const auto start=std::chrono::steady_clock::now();
          for(unsigned row=0;row<height;++row)fn(src.data()+row*width,dst.data()+row*width,width,chroma);
          timing[variant]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
        }
        assert(old==next);
        printf("chroma=%d iteration=%d old-us=%lld candidate-us=%lld\n",chroma,iteration,timing[0],timing[1]);
      }
    }
    puts("Exact scalar output, in-place, guard pages and alternating-order ARM benchmark passed");
}
