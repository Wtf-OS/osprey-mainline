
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
int oldStrip(std::span<uint8_t> bytes, unsigned int width,
                     unsigned int height, unsigned int interval)
{
    if (bytes.size() < 4 || bytes[0] != 0xff || bytes[1] != 0xd8 ||
        bytes[bytes.size() - 2] != 0xff || bytes.back() != 0xd9)
        return -EINVAL;
    bool sof = false, dri = false;
    for (size_t p = 2; p + 4 <= bytes.size();) {
        if (bytes[p] != 0xff)
            return -EINVAL;
        const unsigned int marker = bytes[p + 1];
        if (marker != 0xc0 && marker != 0xc4 && marker != 0xdb && marker != 0xdd &&
            marker != 0xda && marker != 0xfe && (marker < 0xe0 || marker > 0xef))
            return -EINVAL;
        p += 2;
        const unsigned int length = (unsigned(bytes[p]) << 8) | bytes[p + 1];
        if (length < 2 || length > bytes.size() - p)
            return -EINVAL;
        if (marker == 0xc0) {
            if (sof || length != 17 || bytes[p + 2] != 8 || bytes[p + 7] != 3 ||
                ((unsigned(bytes[p + 5]) << 8) | bytes[p + 6]) != width)
                return -EINVAL;
            sof = true;
            bytes[p + 3] = height >> 8;
            bytes[p + 4] = height & 255;
        }
        if (marker == 0xdd) {
            if (dri || length != 4 ||
                ((unsigned(bytes[p + 2]) << 8) | bytes[p + 3]) != interval)
                return -EINVAL;
            dri = true;
        }
        if (marker == 0xda) {
            if (!sof || !dri || length != 12 || p + length > bytes.size() - 2)
                return -EINVAL;
            const size_t begin = p + length;
            for (size_t i = begin; i < bytes.size() - 2; ++i) {
                if (bytes[i] == 0xff) {
                    if (i + 1 >= bytes.size() - 2 || bytes[i + 1] != 0)
                        return -EINVAL;
                    ++i;
                }
            }
            return begin;
        }
        p += length;
    }
    return -EINVAL;
}

int newStrip(std::span<uint8_t> bytes, unsigned int width,
                     unsigned int height, unsigned int interval)
{
    if (bytes.size() < 4 || bytes[0] != 0xff || bytes[1] != 0xd8 ||
        bytes[bytes.size() - 2] != 0xff || bytes.back() != 0xd9)
        return -EINVAL;
    bool sof = false, dri = false;
    for (size_t p = 2; p + 4 <= bytes.size();) {
        if (bytes[p] != 0xff)
            return -EINVAL;
        const unsigned int marker = bytes[p + 1];
        if (marker != 0xc0 && marker != 0xc4 && marker != 0xdb && marker != 0xdd &&
            marker != 0xda && marker != 0xfe && (marker < 0xe0 || marker > 0xef))
            return -EINVAL;
        p += 2;
        const unsigned int length = (unsigned(bytes[p]) << 8) | bytes[p + 1];
        if (length < 2 || length > bytes.size() - p)
            return -EINVAL;
        if (marker == 0xc0) {
            if (sof || length != 17 || bytes[p + 2] != 8 || bytes[p + 7] != 3 ||
                ((unsigned(bytes[p + 5]) << 8) | bytes[p + 6]) != width)
                return -EINVAL;
            sof = true;
            bytes[p + 3] = height >> 8;
            bytes[p + 4] = height & 255;
        }
        if (marker == 0xdd) {
            if (dri || length != 4 ||
                ((unsigned(bytes[p + 2]) << 8) | bytes[p + 3]) != interval)
                return -EINVAL;
            dri = true;
        }
        if (marker == 0xda) {
            if (!sof || !dri || length != 12 || p + length > bytes.size() - 2)
                return -EINVAL;
            const size_t begin = p + length;
            for (size_t i = begin; i < bytes.size() - 2; ++i) {
#ifdef __ARM_NEON
                if (bytes.size() - 2 - i >= 16) {
                    const uint64x2_t markers = vreinterpretq_u64_u8(
                        vceqq_u8(vld1q_u8(bytes.data() + i), vdupq_n_u8(0xff)));
                    if (!(vgetq_lane_u64(markers, 0) | vgetq_lane_u64(markers, 1))) {
                        i += 15;
                        continue;
                    }
                }
#endif
                if (bytes[i] == 0xff) {
                    if (i + 1 >= bytes.size() - 2 || bytes[i + 1] != 0)
                        return -EINVAL;
                    ++i;
                }
            }
            return begin;
        }
        p += length;
    }
    return -EINVAL;
}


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
