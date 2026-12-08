from pathlib import Path
import subprocess,sys
base=Path('/home/debian/osprey-port');perf=Path(__file__).resolve().parent
current=(base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
source=(perf/'debayer-before-colour-fused.cpp').read_text()
a=source.index('static int colourToNv12(');b=source.index('\nstatic void smoothLumaRow',a)
old=source[a:b].replace('colourToNv12(', 'colourOld(',1)
head=r'''#include <algorithm>
#include <array>
#include <cassert>
#include <cerrno>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <vector>
#include <sys/mman.h>
#include <unistd.h>
#include <dlfcn.h>
#include <arm_neon.h>
#include <libyuv/convert_from_argb.h>
#include <libyuv/planar_functions.h>
#include <libyuv/cpu_id.h>
'''
wrapper=r'''
static int colourNew(uint8_t *rgb,int rs,uint8_t *y,int ys,uint8_t *uv,int us,int w,int h,bool boost) {
 if(boost&&rgb&&y&&uv&&w>0&&h>0&&rs/4>=w&&ys>=w&&us>=w&&!(w&7))
  return colourToNv12Fused(rgb,rs,y,ys,uv,us,w,h);
 return colourOld(rgb,rs,y,ys,uv,us,w,h,boost);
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
 unsigned cases=0;
 for(int w:{1,2,3,7,8,15,16,24,40,64,1272,1280,2552,4152})
  for(int h:{1,2,3,7})for(int pattern:{0,1,2,3})for(bool boost:{false,true}) {compare(w,h,13,1,boost,pattern);cases++;}
 for(int w:{8,16,1272,1280,4152}){compare(w,3,0,0,true,0);cases++;}
 for(int w:{1272,1280}){compare(w,720,16,7,true,0);cases++;}
 assert(colourNew(nullptr,0,nullptr,0,nullptr,0,0,0,true)==-EINVAL);
 printf("%u exact Y/UV, input preservation and guarded-buffer cases passed\n",cases);fflush(stdout);
 const int w=1280,h=720,rs=w*4;std::vector<uint8_t> initial(rs*h),a(initial.size()),b(initial.size()),y(w*h),uv(w*h/2);
 for(auto &v:initial){seed=seed*1664525+1013904223;v=seed>>24;}
 std::array<long long,8> oldTimes,newTimes;
 for(unsigned trial=0;trial<8;trial++){
  auto timed=[&](bool next){auto &rgb=next?b:a;rgb=initial;auto t=std::chrono::steady_clock::now();for(unsigned i=0;i<20;i++)(next?colourNew:colourOld)(rgb.data(),rs,y.data(),w,uv.data(),w,w,h,true);return std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-t).count()/20;};
  if(trial%2){newTimes[trial]=timed(true);oldTimes[trial]=timed(false);}else{oldTimes[trial]=timed(false);newTimes[trial]=timed(true);}assert(b==initial);
 }
 std::sort(oldTimes.begin(),oldTimes.end());std::sort(newTimes.begin(),newTimes.end());
 printf("720p colour+NV12 old/fused median us %lld/%lld\n",(oldTimes[3]+oldTimes[4])/2,(newTimes[3]+newTimes[4])/2);
}
'''
helper=(perf/'camera-colour-nv12-fused.inc').read_text()
if '--production' in sys.argv:
 a=current.index('// shortcut: saturation is uncalibrated;');b=current.index('static int colourToNv12(',a)
 helper=current[a:b]
 a=b;b=current.index('\nstatic void smoothLumaRow',a)
 method=current[a:b].replace('colourToNv12(', 'colourNew(',1)
 wrapper=method+wrapper[wrapper.index('\nstruct Guarded'):]
p=perf/'check-camera-colour-nv12-fused.cpp';p.write_text(head+old+helper+wrapper)
cc=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(cc),'-std=c++20','-O3','-mcpu=cortex-a53','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++','-I'+str(base/'lineage/external/libyuv/include'),str(p),'-L'+str(base/'lineage/out/target/product/osprey/system/lib'),'-lyuv','-ldl','-o',str(perf/'check-camera-colour-nv12-fused')],check=True)
