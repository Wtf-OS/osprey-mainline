from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
source = base / 'libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp'

def function(text, name):
    begin = text.index('int prepareJpegStrip(')
    end = text.index('constexpr uint8_t expandJpegLuma', begin)
    return text[begin:end].replace('prepareJpegStrip(', name + '(')

old = function((perf / 'encoder-before-jpeg-marker-search.cpp').read_text(), 'oldStrip')
new = function(source.read_text(), 'newStrip')
assert old != new
test = r'''
#ifdef __ARM_NEON
#include <arm_neon.h>
#endif
#include <span>
#include <vector>
#include <cstdint>
#include <cstring>
#include <cerrno>
#include <cassert>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <sys/mman.h>
#include <unistd.h>
'''
test += old + new + r'''
std::vector<uint8_t> fixture(size_t entropy) {
    std::vector<uint8_t> bytes = {
        0xff,0xd8,0xff,0xc0,0,17,8,12,48,16,56,3,
        1,34,0,2,17,1,3,17,1,0xff,0xdd,0,4,1,4,
        0xff,0xda,0,12,3,1,0,2,17,3,17,0,63,0
    };
    bytes.resize(bytes.size() + entropy, 127);
    bytes.push_back(0xff); bytes.push_back(0xd9);
    return bytes;
}
void compare(const std::vector<uint8_t> &bytes) {
    auto a = bytes, b = bytes;
    assert(oldStrip(a,4152,3120,260) == newStrip(b,4152,3120,260));
    assert(a == b);
}
int main() {
    const auto good = fixture(64);
    for (size_t length=0; length<=good.size(); ++length)
        compare({good.begin(),good.begin()+length});
    for (size_t pos=0; pos<good.size(); ++pos)
        for (unsigned value=0; value<256; ++value) {
            auto bytes=good; bytes[pos]=value; compare(bytes);
        }
    for (unsigned pair=0; pair<65536; ++pair) {
        auto bytes=fixture(2); bytes[41]=pair>>8; bytes[42]=pair&255;
        compare(bytes);
    }
    uint32_t random=1;
    for (unsigned round=0; round<3000; ++round) {
        auto bytes=fixture(round%257);
        for (size_t i=41; i+2<bytes.size(); ++i) {
            random=random*1664525+1013904223; bytes[i]=random>>24;
        }
        compare(bytes);
    }
    const size_t page=sysconf(_SC_PAGESIZE);
    auto *mapping=static_cast<uint8_t *>(mmap(nullptr,page*2,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANONYMOUS,-1,0));
    assert(mapping!=MAP_FAILED && mprotect(mapping+page,page,PROT_NONE)==0);
    for (size_t length=0; length<100; ++length) {
        auto a=fixture(length); auto expected=a;
        const int result=oldStrip(expected,4152,3120,260);
        auto *start=mapping+page-a.size(); memcpy(start,a.data(),a.size());
        assert(newStrip({start,a.size()},4152,3120,260)==result);
        assert(std::equal(expected.begin(),expected.end(),start));
        if (length) {
            a[a.size()-3]=0xff; expected=a;
            const int invalid=oldStrip(expected,4152,3120,260);
            memcpy(start,a.data(),a.size());
            assert(newStrip({start,a.size()},4152,3120,260)==invalid);
        }
    }
    assert(munmap(mapping,page*2)==0);
    auto bytes=fixture(4*1024*1024);
    for(size_t i=41;i+3<bytes.size();i+=257) {bytes[i]=0xff;bytes[i+1]=0;}
    for(int round=0;round<8;++round) {
        long long timings[2]{};
        for(int order=0;order<2;++order) {
            int candidate=(order+round)%2;
            const auto start=std::chrono::steady_clock::now();
            const int result=candidate?newStrip(bytes,4152,3120,260):oldStrip(bytes,4152,3120,260);
            assert(result==41);
            timings[candidate]=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-start).count();
        }
        printf("round=%d old_us=%lld new_us=%lld\n",round,timings[0],timings[1]);
    }
    puts("Marker-search equivalence, malformed streams, tails and guard pages passed");
}
'''
cpp = perf / 'check-camera-jpeg-marker-search.cpp'
cpp.write_text(test)
host = base / 'check-camera-jpeg-marker-search-host'
subprocess.run(['g++', '-std=c++20', '-O2', '-fsanitize=address,undefined', str(cpp), '-o', str(host)], check=True)
subprocess.run([str(host)], check=True)
compiler = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi29-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O2', '-static-libstdc++', str(cpp), '-o', str(cpp.with_suffix(''))], check=True)
