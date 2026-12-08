from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');source=(base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
helper=r'''
template<bool addAlphaByte, bool ccmEnabled, unsigned int pattern>
int New::raw10Neon(uint8_t *&dst, const uint8_t *src[])
{
 const int bytes=window_.width*5/4;
 const uint8_t centerKeys[]={2,3,4,5,7,8,9,10};
 const uint8_t leftKeys[]={0,2,3,4,5,7,8,9};
 const uint8_t rightKeys[]={3,4,5,7,8,9,10,12};
 const uint8x8_t ck=vld1_u8(centerKeys),lk=vld1_u8(leftKeys),rk=vld1_u8(rightKeys);
 const uint8x8_t even=vcreate_u8(0x00ff00ff00ff00ffULL);
 int x=0;
 // Leave the last group scalar so the vector load needs no extra border bytes.
 for(;x+10<bytes;){
  auto gather=[](uint8x16_t v,uint8x8_t keys){uint8x8x2_t table={{vget_low_u8(v),vget_high_u8(v)}};return vtbl2_u8(table,keys);};
  uint8x16_t p=vld1q_u8(src[0]+x-2),c=vld1q_u8(src[1]+x-2),n=vld1q_u8(src[2]+x-2);
  uint8x8_t pc=gather(p,ck),cc=gather(c,ck),nc=gather(n,ck),cl=gather(c,lk),cr=gather(c,rk);
  uint8x8_t horizontal=vshrn_n_u16(vaddl_u8(cl,cr),1);
  uint8x8_t vertical=vshrn_n_u16(vaddl_u8(pc,nc),1);
  uint8x8_t cross=vshrn_n_u16(vaddq_u16(vaddl_u8(pc,nc),vaddl_u8(cl,cr)),2);
  uint8x8_t diagonal=vshrn_n_u16(vaddq_u16(vaddl_u8(gather(p,lk),gather(p,rk)),vaddl_u8(gather(n,lk),gather(n,rk))),2);
  uint8x8_t bv,gv,rv;
  if constexpr(pattern==0){bv=vbsl_u8(even,cc,horizontal);gv=vbsl_u8(even,cross,cc);rv=vbsl_u8(even,diagonal,vertical);}
  if constexpr(pattern==1){bv=vbsl_u8(even,vertical,diagonal);gv=vbsl_u8(even,cc,cross);rv=vbsl_u8(even,horizontal,cc);}
  if constexpr(pattern==2){bv=vbsl_u8(even,horizontal,cc);gv=vbsl_u8(even,cc,cross);rv=vbsl_u8(even,vertical,diagonal);}
  if constexpr(pattern==3){bv=vbsl_u8(even,diagonal,vertical);gv=vbsl_u8(even,cross,cc);rv=vbsl_u8(even,cc,horizontal);}
  uint8_t samplesB[8],samplesG[8],samplesR[8];vst1_u8(samplesB,bv);vst1_u8(samplesG,gv);vst1_u8(samplesR,rv);
  for(unsigned int i=0;i<8;i++){STORE_PIXEL(samplesB[i],samplesG[i],samplesR[i])}
  x+=2;
 }
 return x;
}
'''
(perf/'raw10-neon-helper.txt').write_text(helper)
names=['BGBG','GRGR','GBGB','RGRG']
def method(name):
 a=source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_'+name);opening=source.index('{',a);depth=1;b=opening+1
 while depth:depth+=(source[b]=='{')-(source[b]=='}');b+=1
 return source[a:b]
macros=source[source.index('#define GAMMA('):source.index('template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')]
head=r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdint>
#include <cstdio>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#include <arm_neon.h>
struct Tables {
 struct CcmColumn{int16_t r,g,b;};
 std::array<CcmColumn,256> redCcm_,greenCcm_,blueCcm_;
 std::array<uint8_t,256> red_,green_,blue_,gammaLut_;
 struct{int width;}window_;
};
'''
for className in ['Old','New']:
 head+='struct '+className+' : Tables {\n'
 for name in names:head+='template<bool addAlphaByte,bool ccmEnabled> void debayer10P_'+name+'_BGR888(uint8_t*,const uint8_t*[]);\n'
 if className=='New':head+='template<bool addAlphaByte,bool ccmEnabled,unsigned int pattern> int raw10Neon(uint8_t*&,const uint8_t*[]);\n'
 head+='};\n'
code=head+macros+helper
for pattern,name in enumerate(names):
 m=method(name);code+=m.replace('DebayerCpu::','Old::')+'\n'
 m=m.replace('DebayerCpu::','New::').replace('for (int x = 0; x < widthInBytes;)',f'int x=raw10Neon<addAlphaByte,ccmEnabled,{pattern}>(dst,src);\n\tfor (; x < widthInBytes;)');code+=m+'\n'
code+=r'''
template<bool alpha,bool ccm> void compare(Old &old,New &next,const uint8_t *src[]){
 unsigned width=old.window_.width;std::vector<uint8_t>a(width*(alpha?4:3)+64,73),b=a;
'''
for name in names:code+=f'old.debayer10P_{name}_BGR888<alpha,ccm>(a.data(),src);next.debayer10P_{name}_BGR888<alpha,ccm>(b.data(),src);assert(a==b);\n'
code+=r'''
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
  auto timed=[&](auto &obj,auto &dst){auto t=std::chrono::steady_clock::now();for(unsigned row=0;row<720;row++)obj.template debayer10P_GRGR_BGR888<true,true>(dst.data(),src);return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count();};
  if(trial%2){nt[trial]=timed(next,b);ot[trial]=timed(old,a);}else{ot[trial]=timed(old,a);nt[trial]=timed(next,b);}assert(a==b);
 }
 std::sort(ot.begin(),ot.end());std::sort(nt.begin(),nt.end());
 printf("RAW10 four-pattern/CCM/alpha/tail/guard-page exact-byte tests passed; 720p scalar/NEON median us %lld/%lld\n",(ot[3]+ot[4])/2,(nt[3]+nt[4])/2);
}
''';cpp=perf/'check-camera-raw10-neon.cpp';cpp.write_text(code)
compiler=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++';subprocess.run([str(compiler),'-std=c++20','-O3','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++',str(cpp),'-o',str(perf/'check-camera-raw10-neon')],check=True)

