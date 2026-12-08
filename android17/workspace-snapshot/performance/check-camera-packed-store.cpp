
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#include <cstring>
struct Tables {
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
void Old::debayer10P_BGBG_BGR888(uint8_t *dst, const uint8_t *src[])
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
void Old::debayer10P_GRGR_BGR888(uint8_t *dst, const uint8_t *src[])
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
void Old::debayer10P_GBGB_BGR888(uint8_t *dst, const uint8_t *src[])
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
void Old::debayer10P_RGRG_BGR888(uint8_t *dst, const uint8_t *src[])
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

#undef GAMMA
#undef STORE_PIXEL
#undef BGGR_BGR888
#undef GRBG_BGR888
#undef GBRG_BGR888
#undef RGGB_BGR888
#define GAMMA(value) \
	*dst++ = gammaLut_[std::clamp(value, 0, static_cast<int>(gammaLut_.size()) - 1)]

#define STORE_PIXEL(b_, g_, r_) \
    if constexpr (ccmEnabled) { \
        const CcmColumn &blue = blueCcm_[b_]; \
        const CcmColumn &green = greenCcm_[g_]; \
        const CcmColumn &red = redCcm_[r_]; \
        GAMMA(blue.b + green.b + red.b); \
        GAMMA(blue.g + green.g + red.g); \
        GAMMA(blue.r + green.r + red.r); \
        if constexpr (addAlphaByte) \
            *dst++ = 255; \
    } else { \
        const uint8_t pixel[] = { blue_[b_], green_[g_], red_[r_], 255 }; \
        std::memcpy(dst, pixel, addAlphaByte ? 4 : 3); \
        dst += addAlphaByte ? 4 : 3; \
    } \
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
void New::debayer10P_BGBG_BGR888(uint8_t *dst, const uint8_t *src[])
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
void New::debayer10P_GRGR_BGR888(uint8_t *dst, const uint8_t *src[])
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
void New::debayer10P_GBGB_BGR888(uint8_t *dst, const uint8_t *src[])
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
void New::debayer10P_RGRG_BGR888(uint8_t *dst, const uint8_t *src[])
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

#undef GAMMA
#undef STORE_PIXEL
#undef BGGR_BGR888
#undef GRBG_BGR888
#undef GBRG_BGR888
#undef RGGB_BGR888
template<bool alpha,bool ccm> void compare(Old &old,New &next,const uint8_t *src[]){
 unsigned width=old.window_.width;std::vector<uint8_t>a(width*(alpha?4:3)+64,73),b=a;
old.debayer10P_BGBG_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_BGBG_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_GRGR_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_GRGR_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_GBGB_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_GBGB_BGR888<alpha,ccm>(b.data(),src);assert(a==b);
old.debayer10P_RGRG_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_RGRG_BGR888<alpha,ccm>(b.data(),src);assert(a==b);

 for(unsigned i=width*(alpha?4:3);i<a.size();i++)assert(a[i]==73);
}
int main(){
 Old old;New next;unsigned seed=123;
 for(unsigned i=0;i<256;i++){
  auto fill=[&](auto &a,auto &b){seed=seed*1664525+1013904223;a.r=int16_t(seed>>16);seed=seed*1664525+1013904223;a.g=int16_t(seed>>16);seed=seed*1664525+1013904223;a.b=int16_t(seed>>16);b=a;};
  fill(old.redCcm_[i],next.redCcm_[i]);fill(old.greenCcm_[i],next.greenCcm_[i]);fill(old.blueCcm_[i],next.blueCcm_[i]);
  old.red_[i]=next.red_[i]=uint8_t(i*3);old.green_[i]=next.green_[i]=uint8_t(i*5);old.blue_[i]=next.blue_[i]=uint8_t(i*7);old.gammaLut_[i]=next.gammaLut_[i]=uint8_t(i*17);
 }
 size_t page=sysconf(_SC_PAGESIZE);std::array<uint8_t*,3> maps;
 for(auto &v:maps){v=(uint8_t*)mmap(nullptr,page*4,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0);assert(v!=MAP_FAILED);assert(!mprotect(v,page,PROT_NONE));assert(!mprotect(v+page*3,page,PROT_NONE));}
 for(unsigned width:std::vector<unsigned>{4,8,12,16,20,28,32,60,64,68,1272,1280,2552,4152}) for(unsigned trial=0;trial<8;trial++){
  old.window_.width=next.window_.width=width;const uint8_t *src[3];
  for(unsigned row=0;row<3;row++){auto *start=maps[row]+page*3-(width*5/4+1);for(int x=-2;x<=int(width*5/4);x++){seed=seed*1664525+1013904223;start[x]=seed>>24;}src[row]=start;}
  compare<false,false>(old,next,src);compare<false,true>(old,next,src);compare<true,false>(old,next,src);compare<true,true>(old,next,src);
 }
 for(auto v:maps)munmap(v,page*4);
 for(unsigned i=0;i<256;i++){
  old.redCcm_[i]={int16_t(i*120/100),int16_t(-int(i)/12),int16_t(-int(i)/9)};old.greenCcm_[i]={int16_t(-int(i)/10),int16_t(i*110/100),int16_t(-int(i)/9)};old.blueCcm_[i]={int16_t(-int(i)/10),int16_t(-int(i)/12),int16_t(i*115/100)};
  next.redCcm_[i]=old.redCcm_[i];next.greenCcm_[i]=old.greenCcm_[i];next.blueCcm_[i]=old.blueCcm_[i];
 }
 old.window_.width=next.window_.width=1280;std::array<std::vector<uint8_t>,3> rows;const uint8_t *src[3];for(unsigned r=0;r<3;r++){rows[r].resize(1280*5/4+3);for(auto &v:rows[r]){seed=seed*1664525+1013904223;v=seed>>24;}src[r]=rows[r].data()+2;}
 std::vector<uint8_t>a(1280*4),b(a.size());std::array<long long,8> ot,nt;
 for(unsigned trial=0;trial<8;trial++){
  auto timed=[&](auto &obj,auto &dst){auto t=std::chrono::steady_clock::now();for(unsigned row=0;row<720;row++)obj.template debayer10P_GRGR_BGR888<true,false>(dst.data(),src);return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();};
  if(trial%2){nt[trial]=timed(next,b);ot[trial]=timed(old,a);}else{ot[trial]=timed(old,a);nt[trial]=timed(next,b);}assert(a==b);
 }
 std::sort(ot.begin(),ot.end());std::sort(nt.begin(),nt.end());
 printf("RAW10 four-pattern/CCM/alpha/tail/guard-page exact-byte tests passed; 720p scalar/packed store median us %lld/%lld\n",(ot[3]+ot[4])/2,(nt[3]+nt[4])/2);
}
