// Compare identical chroma filtering into cached scratch or the actual DMA heap.
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <libyuv/scale_uv.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <algorithm>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <vector>

int main()
{
    int heap = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC);
    assert(heap >= 0);
    for (unsigned width : {1280U, 4152U}) {
        const unsigned height = width == 1280 ? 720 : 3120;
        const unsigned stride = (width + 127) & ~127U;
        const unsigned cw = width / 2, ch = height / 2;
        const unsigned sw = (cw + 1) / 2, sh = (ch + 1) / 2;
        const size_t bytes = size_t(stride) * ch;
        std::vector<uint8_t> source(bytes), smooth(size_t(sw) * sh * 2), cached(bytes), expected(bytes);
        uint32_t random = 1;
        for (auto &sample : source) { random = random * 1664525 + 1013904223; sample = random >> 24; }
        dma_heap_allocation_data allocation{};
        allocation.len = (bytes + 4095) & ~size_t(4095);
        allocation.fd_flags = O_RDWR | O_CLOEXEC;
        assert(ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation) == 0);
        auto *output = static_cast<uint8_t *>(mmap(nullptr, allocation.len, PROT_READ | PROT_WRITE, MAP_SHARED, allocation.fd, 0));
        assert(output != MAP_FAILED);
        auto sync = [&](unsigned long long flags) {
            dma_buf_sync operation{}; operation.flags = flags;
            assert(ioctl(allocation.fd, DMA_BUF_IOCTL_SYNC, &operation) == 0);
        };
        for (unsigned round = 0; round < 10; ++round) {
            long long timing[2]{};
            for (unsigned order = 0; order < 2; ++order) {
                const unsigned direct = (order + round) % 2;
                sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
                auto begin = std::chrono::steady_clock::now();
                assert(libyuv::UVScale(source.data(), stride, cw, ch, smooth.data(), sw * 2, sw, sh, libyuv::kFilterBox) == 0);
                uint8_t *destination = direct ? output : cached.data();
                assert(libyuv::UVScale(smooth.data(), sw * 2, sw, sh, destination, stride, cw, ch, libyuv::kFilterBilinear) == 0);
                for (unsigned row = 0; row < ch; ++row)
                    memcpy(destination + size_t(row) * stride + width, source.data() + size_t(row) * stride + width, stride - width);
                if (!direct) memcpy(output, cached.data(), bytes);
                sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
                timing[direct] = std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - begin).count();
                sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
                if (!direct) memcpy(expected.data(), output, bytes);
                else if (round || order) assert(memcmp(expected.data(), output, bytes) == 0);
                sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
            }
            printf("width=%u round=%u cached_us=%lld direct_us=%lld\n", width, round, timing[0], timing[1]);
            fflush(stdout);
        }
        assert(munmap(output, allocation.len) == 0);
        close(allocation.fd);
    }
    close(heap);
    puts("DMA chroma output and padding match");
}
