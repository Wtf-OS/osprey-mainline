from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'
helper='''static void smoothLumaRow(uint8_t *original, const uint8_t *smooth, size_t width)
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

'''
old='''							for (int col = 0; col < width; ++col) {
								const unsigned int i = row * nv12Stride_ + col;
								if (std::abs(int(original[i]) - smooth[i]) <= 8)
									original[i] = smooth[i];
							}'''
new='''							smoothLumaRow(original + row * nv12Stride_,
								      smooth + row * nv12Stride_, width);'''
def change(s):
 assert s.count(old)==1
 s=s.replace('#include <algorithm>','#include <algorithm>\n#if defined(__ARM_NEON)\n#include <arm_neon.h>\n#endif')
 s=s.replace('namespace libcamera {','namespace libcamera {\n\n'+helper,1)
 return s.replace(old,new)
p.write_text(change(p.read_text()))
(perf/'debayer-luma-neon-production.cpp').write_text(change((perf/'debayer-before-latency-probe.cpp').read_text()))
code=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cstdio>
#include <vector>
#include <chrono>
#include <sys/mman.h>
#include <unistd.h>
#include <arm_neon.h>
#ifndef __ARM_NEON
#error NEON required
#endif
'''+helper+r'''
int main(){
 const size_t page=sysconf(_SC_PAGESIZE);
 auto *a=(uint8_t*)mmap(nullptr,page*3,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_PRIVATE,-1,0);
 auto *b=(uint8_t*)mmap(nullptr,page*3,PROT_READ|PROT_WRITE,MAP_ANONYMOUS|MAP_PRIVATE,-1,0);
 assert(a!=MAP_FAILED && b!=MAP_FAILED);
 assert(!mprotect(a+page*2,page,PROT_NONE) && !mprotect(b+page*2,page,PROT_NONE));
 for(unsigned width=0;width<=65;width++) for(unsigned x=0;x<256;x++) for(unsigned y=0;y<256;y++){
  uint8_t *orig=a+page*2-width,*smooth=b+page*2-width;
  std::fill(orig,orig+width,x);std::fill(smooth,smooth+width,y);
  smoothLumaRow(orig,smooth,width);
  const unsigned expected=std::abs(int(x)-int(y))<=8?y:x;
  for(unsigned col=0;col<width;col++) assert(orig[col]==expected && smooth[col]==y);
 }
 munmap(a,page*3);munmap(b,page*3);
 std::vector<uint8_t> a1(4152*3120),a2(a1.size()),filtered(a1.size());
 for(size_t x=0;x<a1.size();x++){a1[x]=x%256;filtered[x]=(x*17)%256;}a2=a1;
 auto start=std::chrono::steady_clock::now();
 for(unsigned row=0;row<3120;row++)smoothLumaRow(a1.data()+row*4152,filtered.data()+row*4152,4152);
 auto middle=std::chrono::steady_clock::now();
 for(size_t x=0;x<a2.size();x++)if(std::abs(int(a2[x])-int(filtered[x]))<=8)a2[x]=filtered[x];
 auto end=std::chrono::steady_clock::now();assert(a1==a2);
 printf("NEON luma exact-byte/all-pairs/tails/guard-page checks passed; 13MP NEON/scalar %lld/%lld us\n",(long long)std::chrono::duration_cast<std::chrono::microseconds>(middle-start).count(),(long long)std::chrono::duration_cast<std::chrono::microseconds>(end-middle).count());
}
'''
cpp=perf/'check-camera-luma-neon.cpp';cpp.write_text(code)
compiler=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler),'-std=c++20','-O2','-mfpu=neon','-fno-vectorize','-fno-slp-vectorize','-Wall','-Wextra','-Werror','-static-libstdc++',str(cpp),'-o',str(perf/'check-camera-luma-neon')],check=True)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
