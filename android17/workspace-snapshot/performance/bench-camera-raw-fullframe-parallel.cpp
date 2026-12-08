#include <thread>
#include <cstring>
#include <bit>
static_assert(std::endian::native == std::endian::little);

#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
struct Tables {
 std::array<uint32_t,256> redPacked_,greenPacked_,bluePacked_;
 struct CcmColumn{int16_t r,g,b;};
 std::array<CcmColumn,256> redCcm_,greenCcm_,blueCcm_;
 std::array<uint8_t,256> red_,green_,blue_,gammaLut_;
 struct{int width;}window_;
};
struct Old : Tables {
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_BGBG_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GRGR_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GBGB_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_RGRG_BGR888(uint8_t*,const uint8_t*[]);
};
struct New : Tables {
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_BGBG_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GRGR_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_GBGB_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled> void debayer10P_RGRG_BGR888(uint8_t*,const uint8_t*[]);
template<bool addAlphaByte,bool ccmEnabled,unsigned int pattern> int raw10Neon(uint8_t*&,const uint8_t*[]);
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
__attribute__((noinline)) void Old::debayer10P_BGBG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void Old::debayer10P_GRGR_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void Old::debayer10P_GBGB_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void Old::debayer10P_RGRG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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

#undef STORE_PIXEL
#define STORE_PIXEL(b_, g_, r_)                         \
	if constexpr (!ccmEnabled && addAlphaByte) { \
		const uint32_t packed = bluePacked_[b_] | greenPacked_[g_] | redPacked_[r_]; \
		std::memcpy(dst, &packed, 4); dst += 4; \
	} else if constexpr (ccmEnabled) {                     \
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
	if constexpr (addAlphaByte && ccmEnabled)                     \
		*dst++ = 255;                           \
	x++;

template<bool addAlphaByte, bool ccmEnabled>
__attribute__((noinline)) void New::debayer10P_BGBG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void New::debayer10P_GRGR_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void New::debayer10P_GBGB_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
__attribute__((noinline)) void New::debayer10P_RGRG_BGR888(uint8_t *__restrict dst, const uint8_t *src[])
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
template<bool alpha,bool ccm> void compare(Old &old,New &next,const uint8_t *src[]){
 unsigned width=old.window_.width;std::vector<uint8_t>a(width*(alpha?4:3)+64,73),b=a;
old.debayer10P_BGBG_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_BGBG_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_GRGR_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_GRGR_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_GBGB_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_GBGB_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_RGRG_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_RGRG_BGR888<alpha,ccm>(b.data(),src);assert(a==b);

 for(unsigned i=width*(alpha?4:3);i<a.size();i++)assert(a[i]==73);
}

static uint64_t checksum(const std::vector<uint8_t> &bytes) {
 uint64_t sum=1469598103934665603ULL;
 for(uint8_t byte:bytes)sum=(sum^byte)*1099511628211ULL;
 return sum;
}
int main() {
 Old old;New candidate;
 for(unsigned i=0;i<256;++i) {
  old.blue_[i]=candidate.blue_[i]=uint8_t(i*7);
  old.green_[i]=candidate.green_[i]=uint8_t(i*5);
  old.red_[i]=candidate.red_[i]=uint8_t(i*3);
  candidate.bluePacked_[i]=uint32_t(candidate.blue_[i])|0xff000000U;
  candidate.greenPacked_[i]=uint32_t(candidate.green_[i])<<8;
  candidate.redPacked_[i]=uint32_t(candidate.red_[i])<<16;
 }
 for(unsigned width:{1280U,4152U}) {
  unsigned height=width==1280?720:3120;
  old.window_.width=candidate.window_.width=width;
  size_t stride=width*5/4+4;
  std::vector<uint8_t> raw(stride*height),rgb(size_t(width)*height*4);
  uint32_t random=1;
  for(auto &byte:raw){random=random*1664525+1013904223;byte=random>>24;}
  uint64_t reference=0;
  for(unsigned round=0;round<6;++round) {
   for(unsigned order=0;order<2;++order) {
    bool packed=(order+round)%2;
    auto begin=std::chrono::steady_clock::now();
    auto render=[&](auto &engine) {
     auto rows = [&](unsigned first, unsigned last) {
     for(unsigned y=first;y<last;++y) {
      const uint8_t *rows[]={raw.data()+size_t(y?y-1:1)*stride+2,raw.data()+size_t(y)*stride+2,raw.data()+size_t(y+1<height?y+1:height-2)*stride+2};
      auto *out=rgb.data()+size_t(y)*width*4;
      if(y&1)engine.template debayer10P_GRGR_BGR888<true,false>(out,rows);
      else engine.template debayer10P_BGBG_BGR888<true,false>(out,rows);
     }
     };
     std::array<std::thread,3> workers;
     for(unsigned i=0;i<3;++i)workers[i]=std::thread(rows,i*height/4,(i+1)*height/4);
     rows(3*height/4,height);
     for(auto &worker:workers)worker.join();
    };
    if(packed)render(candidate);else render(old);
    auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-begin).count();
    auto hash=checksum(rgb);if(reference)assert(hash==reference);else reference=hash;
    printf("bits=%zu width=%u round=%u packed=%d us=%lld hash=%016llx\n",sizeof(void*)*8,width,round,packed,(long long)us,(unsigned long long)hash);fflush(stdout);
   }
  }
 }
}
