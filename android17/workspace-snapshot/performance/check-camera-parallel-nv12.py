from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
source = (base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
a = source.index('static int colourToNv12(')
helper = source[a:source.index('\n}\n', a) + 2]
code = '''#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <vector>
#include <cstdio>
#include <thread>
#include <libyuv.h>
''' + helper + '''
int main() {
 unsigned cases=0;
 for(auto size:std::vector<std::pair<int,int>>{{2,2},{6,6},{18,10},{1272,720},{1280,720},{2552,1920},{4152,3120}})
 for(int count:{1,2,3,4,8}) for(int extra:{0,64}) for(bool boost:{false,true}) {
  int w=size.first,h=size.second,rs=w*4+extra,ns=(w+127)&~127;
  int lines=(h/count)&~1;
  std::vector<uint8_t> rgb(rs*h+64),ref,y(ns*h+64,16),yr=y,uv(ns*((h+1)/2)+64,128),ur=uv;
  unsigned random=123;for(auto &v:rgb){random=random*1664525+1013904223;v=random>>24;}ref=rgb;
  assert(colourToNv12(ref.data(),rs,yr.data(),ns,ur.data(),ns,w,h,boost)==0);
  if(lines==0) {
   assert(colourToNv12(rgb.data(),rs,y.data(),ns,uv.data(),ns,w,h,boost)==0);
  } else {
   std::vector<std::thread> workers;
   for(int index=0;index<count;index++) workers.emplace_back([&,index]{
    int start=index*lines,end=index==count-1?h:start+lines;
    assert(colourToNv12(rgb.data()+size_t(start)*rs,rs,y.data()+size_t(start)*ns,ns,
       uv.data()+size_t(start/2)*ns,ns,w,end-start,boost)==0);
   });
   for(auto &worker:workers)worker.join();
  }
  assert(rgb==ref && y==yr && uv==ur);cases++;
 }
 printf("Parallel conversion: %u complete RGB/Y/UV/padding/canary cases passed\\n",cases);
}
'''
p = perf / 'check-camera-parallel-nv12.cpp'
p.write_text(code)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-pthread','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p),'-lyuv','-o','/tmp/check-camera-parallel-nv12'],check=True)
subprocess.run(['/tmp/check-camera-parallel-nv12'],check=True)
compiler = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler),'-std=c++20','-O2','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++','-I'+str(base/'lineage/external/libyuv/include'),str(p),str(perf/'libyuv-phone.so'),'-o',str(perf/'check-camera-parallel-nv12')],check=True)
