
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <chrono>
#include <arm_neon.h>
struct OldColumn {int16_t r,g,b;};
struct NewColumn {int16_t r,g,b,pad=0;};
static_assert(sizeof(NewColumn)==8);
template<class Column> struct Tables {
 using CcmColumn=Column;
 std::array<Column,256> blueCcm_,greenCcm_,redCcm_;
 std::array<uint8_t,256> gammaLut_;
 std::array<uint8_t,256> red_{},green_{},blue_{};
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

struct Old : Tables<OldColumn> {

 void render(const uint8_t *keys,uint8_t *dst,unsigned n){
 [[maybe_unused]] constexpr bool ccmEnabled=true,addAlphaByte=true;
 for(unsigned x=0;x<n;){STORE_PIXEL(keys[x*3],keys[x*3+1],keys[x*3+2])}
 }
};
#undef STORE_PIXEL
#define STORE_PIXEL(b_, g_, r_) \
 const auto &blue = blueCcm_[b_]; \
 const auto &green = greenCcm_[g_]; \
 const auto &red = redCcm_[r_]; \
 int32x4_t v = vaddw_s16(vaddl_s16(vld1_s16(&blue.r), vld1_s16(&green.r)), vld1_s16(&red.r)); \
 v = vmaxq_s32(v, vdupq_n_s32(0)); \
 v = vminq_s32(v, vdupq_n_s32(255)); \
 *dst++ = gammaLut_[vgetq_lane_s32(v,2)]; \
 *dst++ = gammaLut_[vgetq_lane_s32(v,1)]; \
 *dst++ = gammaLut_[vgetq_lane_s32(v,0)]; \
 *dst++ = 255; \
 x++;
struct New : Tables<NewColumn> {

 void render(const uint8_t *keys,uint8_t *dst,unsigned n){
 [[maybe_unused]] constexpr bool ccmEnabled=true,addAlphaByte=true;
 for(unsigned x=0;x<n;){STORE_PIXEL(keys[x*3],keys[x*3+1],keys[x*3+2])}
 }
};

int main(){
 Old old;New next;unsigned seed=123;
 for(int mode:{0,1}){
  for(unsigned i=0;i<256;i++){
   auto fill=[&](auto &a,auto &b,int channel){
    seed=seed*1664525+1013904223;a.r=int16_t(seed>>16);
    seed=seed*1664525+1013904223;a.g=int16_t(seed>>16);
    seed=seed*1664525+1013904223;a.b=int16_t(seed>>16);
    if(mode){a.r=(channel==0?int(i)*120/100:-int(i)/10);a.g=(channel==1?int(i)*110/100:-int(i)/12);a.b=(channel==2?int(i)*115/100:-int(i)/9);}
    b.r=a.r;b.g=a.g;b.b=a.b;
   };
   fill(old.redCcm_[i],next.redCcm_[i],0);fill(old.greenCcm_[i],next.greenCcm_[i],1);fill(old.blueCcm_[i],next.blueCcm_[i],2);
   old.gammaLut_[i]=next.gammaLut_[i]=uint8_t((i*17+11)%256);
  }
  for(unsigned n:{0,1,17,257,65536}){
   std::vector<uint8_t> keys(n*3);for(auto &v:keys){seed=seed*1664525+1013904223;v=seed>>24;}
   std::vector<uint8_t>a(n*4+64,73),b=a;old.render(keys.data(),a.data(),n);next.render(keys.data(),b.data(),n);assert(a==b);
   for(unsigned i=n*4;i<a.size();i++)assert(a[i]==73);
  }
 }
 unsigned n=1280*720;std::vector<uint8_t> keys(n*3),a(n*4),b(n*4);for(auto &v:keys){seed=seed*1664525+1013904223;v=seed>>24;}
 std::array<long long,8> ot,nt;
 for(unsigned trial=0;trial<8;trial++){
  auto timed=[&](auto &obj,auto &dst){auto t=std::chrono::steady_clock::now();obj.render(keys.data(),dst.data(),n);return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();};
  if(trial%2){nt[trial]=timed(next,b);ot[trial]=timed(old,a);}else{ot[trial]=timed(old,a);nt[trial]=timed(next,b);}assert(a==b);
 }
 std::sort(ot.begin(),ot.end());std::sort(nt.begin(),nt.end());
 printf("CCM macro exact-byte signed16 extremes/canaries passed; 720p scalar/NEON median us: %lld/%lld\n",(ot[3]+ot[4])/2,(nt[3]+nt[4])/2);
}
