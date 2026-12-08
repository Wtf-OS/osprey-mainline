#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>
#include <arm_neon.h>
#include <libyuv/scale.h>
#include "luma-row-production-generated.h"
#include "luma-row-stream-candidate.h"

static unsigned int seed = 0x12345678;
static uint8_t randomByte() { seed = seed * 1664525 + 1013904223; return seed >> 24; }

static void check(unsigned int width, unsigned int height, unsigned int padding, bool inPlace,
                  bool benchmark)
{
    const unsigned int stride = width + padding, halfWidth = (width + 1) / 2, halfHeight = (height + 1) / 2;
    const size_t size = size_t(stride) * height, smallSize = size_t(halfWidth) * halfHeight;
    std::vector<uint8_t> original(size), expected(size, 0xa5), actual(size, 0xa5);
    for (auto &value : original) value = randomByte();
    std::vector<uint8_t> oldScratch(smallSize + size, 0x42), newScratch(smallSize + smoothLumaScratchBytes(width,height,stride) + 32, 0x42);
    auto runOld = [&] {
        if (inPlace) expected = original;
        assert(libyuv::ScalePlane(original.data(), stride, width, height, oldScratch.data(),
                                 halfWidth, halfWidth, halfHeight, libyuv::kFilterBox) == 0);
        assert(libyuv::ScalePlane(oldScratch.data(), halfWidth, halfWidth, halfHeight,
                                 oldScratch.data() + smallSize, stride, width, height, libyuv::kFilterBilinear) == 0);
        for (unsigned int row = 0; row < height; ++row) {
            size_t offset = size_t(row) * stride;
            smoothLumaRow(expected.data() + offset, inPlace ? expected.data() + offset : original.data() + offset,
                          oldScratch.data() + smallSize + offset, width);
            if (!inPlace && padding) memcpy(expected.data() + offset + width, original.data() + offset + width, padding);
        }
    };
    auto runNew = [&] {
        if (inPlace) actual = original;
        assert(libyuv::ScalePlane(original.data(), stride, width, height, newScratch.data(),
                                 halfWidth, halfWidth, halfHeight, libyuv::kFilterBox) == 0);
        assert(smoothLumaPlane(actual.data(), inPlace ? actual.data() : original.data(), newScratch.data(),
                        newScratch.data() + smallSize, width, height, stride) == 0);
    };
    runOld(); runNew();
    if (actual != expected) {
        auto i = std::mismatch(actual.begin(), actual.end(), expected.begin()).first - actual.begin();
        fprintf(stderr, "Mismatch %ux%u pad=%u inPlace=%d offset=%td actual=%u expected=%u\n",
                width, height, padding, inPlace, i, actual[i], expected[i]);
        abort();
    }
    assert(std::all_of(newScratch.end() - 32, newScratch.end(), [](uint8_t v) { return v == 0x42; }));
    if (benchmark) {
        std::vector<long long> oldTimes, newTimes;
        for (int i = 0; i < 8; ++i) {
            auto start = std::chrono::steady_clock::now(); runOld();
            auto middle = std::chrono::steady_clock::now(); runNew();
            auto finish = std::chrono::steady_clock::now();
            oldTimes.push_back(std::chrono::duration_cast<std::chrono::microseconds>(middle-start).count());
            newTimes.push_back(std::chrono::duration_cast<std::chrono::microseconds>(finish-middle).count());
        }
        std::sort(oldTimes.begin(),oldTimes.end()); std::sort(newTimes.begin(),newTimes.end());
        printf("%ux%u stride=%u old_scratch=%zu new_scratch=%zu old_us=%lld new_us=%lld parity=exact\n",
               width,height,stride,oldScratch.size(),newScratch.size()-32,oldTimes[4],newTimes[4]); fflush(stdout);
    }
}

int main() {
    unsigned int cases = 0;
    for (int cpu : {0, -1}) {
        libyuv::MaskCpuFlags(cpu);
        for (unsigned int width=1; width<=35; ++width)
            for (unsigned int height=1; height<=19; ++height)
                for (unsigned int padding : {0u, 1u, 16u})
                    for (bool inPlace : {false, true}) { check(width,height,padding,inPlace,false); ++cases; }
        for (auto dimensions : {std::pair{1272u,720u}, std::pair{1920u,1080u},std::pair{2560u,1920u},std::pair{4152u,3120u}}) {
            check(dimensions.first,dimensions.second,8,false,cpu==-1); ++cases;
        }
    }
    printf("%u exact luma row-stream cases passed, including scalar/NEON, edges, padding and in-place output\n",cases);
}
