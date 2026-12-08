#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <cstring>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#if defined(__ARM_NEON)
#include <arm_neon.h>
#endif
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
static void smoothLumaRowTo(uint8_t *destination, const uint8_t *original, const uint8_t *smooth, size_t width)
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

int main(){
 const size_t page=sysconf(_SC_PAGESIZE);uint8_t *maps[3];
 for(auto &p:maps){p=(uint8_t*)mmap(nullptr,page*3,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_PRIVATE,-1,0);assert(p!=MAP_FAILED);assert(!mprotect(p+page*2,page,PROT_NONE));}
 for(unsigned width=0;width<=33;++width)for(unsigned a=0;a<256;++a)for(unsigned b=0;b<256;++b){
  auto *original=maps[0]+page*2-width,*smooth=maps[1]+page*2-width,*dest=maps[2]+page*2-width;
  std::fill(original,original+width,a);std::fill(smooth,smooth+width,b);dest[-1]=0x5a;
  smoothLumaRowTo(dest,original,smooth,width);const unsigned expected=std::abs(int(a)-int(b))<=8?b:a;
  assert(dest[-1]==0x5a);for(unsigned x=0;x<width;++x)assert(dest[x]==expected&&original[x]==a&&smooth[x]==b);
  smoothLumaRowTo(original,original,smooth,width);for(unsigned x=0;x<width;++x)assert(original[x]==expected&&smooth[x]==b);
 }
 for(auto p:maps)munmap(p,page*3);
 puts("all-pairs/out-of-place/in-place/tails/guard-pages passed");fflush(stdout);
 const unsigned width=4152,height=3120,stride=4160;const size_t size=size_t(stride)*height;
 std::vector<uint8_t> source(size),smooth(size),working(size),outputs[2];uint32_t rng=1;
 for(size_t i=0;i<size;++i){rng=rng*1664525+1013904223;source[i]=rng>>24;rng=rng*1664525+1013904223;smooth[i]=rng>>24;}
 for(auto &v:outputs)v.resize(size);
 for(unsigned iteration=0;iteration<8;++iteration){
  for(unsigned order=0;order<2;++order){const unsigned candidate=(iteration+order)%2;working=source;
   const auto start=std::chrono::steady_clock::now();
   if(candidate){for(unsigned y=0;y<height;++y){const size_t off=size_t(y)*stride;smoothLumaRowTo(outputs[1].data()+off,working.data()+off,smooth.data()+off,width);memcpy(outputs[1].data()+off+width,working.data()+off+width,stride-width);}}
   else {for(unsigned y=0;y<height;++y)smoothLumaRow(working.data()+size_t(y)*stride,smooth.data()+size_t(y)*stride,width);memcpy(outputs[0].data(),working.data(),size);}
   auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
   printf("{\"iteration\":%u,\"fused\":%u,\"us\":%lld}\n",iteration,candidate,(long long)us);fflush(stdout);
  }
  assert(outputs[0]==outputs[1]);
 }
 puts("13MP complete-buffer equality including row padding passed");
}
