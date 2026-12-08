from pathlib import Path
import subprocess

root=Path(__file__).resolve().parent
source=Path('/home/debian/osprey-port/libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp').read_text()
helpers=source[source.index('constexpr uint8_t expandJpegLuma'):source.index('struct JPEGPixelFormatInfo')]
code=r'''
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
''' + helpers + r'''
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
    const unsigned width=4152,height=3120;
    std::vector<uint8_t> src(width*height),dst(src.size()),reference(src.size());
    for(size_t x=0;x<src.size();++x) src[x]=uint8_t(x);
    const auto start=std::chrono::steady_clock::now();
    for(unsigned row=0;row<height;++row) expandJpegRow(src.data()+row*width,dst.data()+row*width,width,false);
    const auto middle=std::chrono::steady_clock::now();
    for(size_t x=0;x<src.size();++x) reference[x]=expandJpegLuma(src[x]);
    const auto end=std::chrono::steady_clock::now();
    assert(dst==reference);
    printf("ARM NEON equality/in-place/guard-page tests passed; 13 MP row transform NEON/reference: %lld/%lld us\n",
       (long long)std::chrono::duration_cast<std::chrono::microseconds>(middle-start).count(),
       (long long)std::chrono::duration_cast<std::chrono::microseconds>(end-middle).count());
}
'''
cpp=root/'check-camera-jpeg-range-neon.cpp';binary=root/'check-camera-jpeg-range-neon'
cpp.write_text(code)
compiler='/home/debian/osprey-port/android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([compiler,'-std=c++20','-O2','-mfpu=neon','-fno-vectorize','-fno-slp-vectorize',
                '-Wall','-Wextra','-Werror','-static-libstdc++',str(cpp),'-o',str(binary)],check=True)
print(binary)
