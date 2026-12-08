// Offscreen CPU-only comparison; does not change gralloc or display buffers.
#include <algorithm>
#include <array>
#include <cassert>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <fcntl.h>
#include <linux/dma-buf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <sys/resource.h>
#include <system_error>
#include <unistd.h>
#include <vector>
#include <libyuv/scale.h>
#include <msm_drm.h>

static void require(bool ok, const char *operation)
{
    if (!ok) throw std::system_error(errno, std::generic_category(), operation);
}

struct Fd {
    int value = -1;
    ~Fd() { if (value >= 0) close(value); }
};

struct Buffer {
    int drm;
    uint32_t handle = 0;
    Fd prime;
    uint8_t *data = nullptr;
    size_t length = 0;
    uint64_t offset = 0;
    explicit Buffer(int fd) : drm(fd) {}
    ~Buffer()
    {
        if (data) munmap(data, length);
        if (handle) {
            drm_gem_close closeRequest{};
            closeRequest.handle = handle;
            ioctl(drm, DRM_IOCTL_GEM_CLOSE, &closeRequest);
        }
    }
    void init(uint32_t flags, size_t bytes)
    {
        drm_msm_gem_new request{};
        request.size = bytes;
        request.flags = flags | MSM_BO_SCANOUT;
        require(ioctl(drm, DRM_IOCTL_MSM_GEM_NEW, &request) == 0, "GEM_NEW");
        handle = request.handle;
        drm_prime_handle exportRequest{};
        exportRequest.handle = handle;
        exportRequest.flags = DRM_CLOEXEC | DRM_RDWR;
        exportRequest.fd = -1;
        require(ioctl(drm, DRM_IOCTL_PRIME_HANDLE_TO_FD, &exportRequest) == 0, "PRIME export");
        prime.value = exportRequest.fd;
        drm_msm_gem_info info{};
        info.handle = handle;
        require(ioctl(drm, DRM_IOCTL_MSM_GEM_INFO, &info) == 0, "GEM_INFO");
        auto mapping = mmap(nullptr, bytes, PROT_READ | PROT_WRITE, MAP_SHARED, drm, info.offset);
        require(mapping != MAP_FAILED, "GEM mmap");
        data = static_cast<uint8_t *>(mapping);
        length = bytes;
        offset = info.offset;
        sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
        memset(data, 0xa5, bytes);
        sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    }
    void remap()
    {
        require(munmap(data, length) == 0, "GEM munmap");
        data = nullptr;
        auto mapping = mmap(nullptr, length, PROT_READ | PROT_WRITE, MAP_SHARED, drm, offset);
        require(mapping != MAP_FAILED, "GEM remap");
        data = static_cast<uint8_t *>(mapping);
    }
    void sync(uint64_t flags)
    {
        dma_buf_sync request{flags};
        int ret;
        do { ret = ioctl(prime.value, DMA_BUF_IOCTL_SYNC, &request); } while (ret && (errno == EINTR || errno == EAGAIN));
        require(ret == 0, "DMA_BUF_SYNC");
    }
};

static long long us(std::chrono::steady_clock::time_point a, std::chrono::steady_clock::time_point b)
{
    return std::chrono::duration_cast<std::chrono::microseconds>(b - a).count();
}

int main()
try {
    Fd drm;
    drm.value = open("/dev/dri/renderD128", O_RDWR | O_CLOEXEC);
    require(drm.value >= 0, "open render node");
    char name[32]{};
    drm_version version{};
    version.name = name;
    version.name_len = sizeof(name) - 1;
    require(ioctl(drm.value, DRM_IOCTL_VERSION, &version) == 0, "DRM_VERSION");
    assert(version.name_len == 3 && !memcmp(name, "msm", 3));
    constexpr int width = 1280, height = 720;
    constexpr size_t yBytes = width * height, bytes = yBytes * 3 / 2, guard = 64;
    Buffer wc(drm.value), cached(drm.value);
    wc.init(MSM_BO_WC, bytes + guard);
    cached.init(MSM_BO_CACHED, bytes + guard);
    std::vector<uint8_t> source(bytes);
    uint32_t seed = 123;
    for (auto &value : source) { seed = seed * 1664525 + 1013904223; value = seed >> 24; }
    std::array<std::vector<long long>, 2> totals, copies;
    for (unsigned trial = 0; trial < 24; ++trial) {
        source[0] = trial;
        for (unsigned i = 0; i < 2; ++i) {
            unsigned index = (i + trial) % 2;
            Buffer &buffer = index ? cached : wc;
            auto start = std::chrono::steady_clock::now();
            buffer.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
            auto copyStart = std::chrono::steady_clock::now();
            int ret = libyuv::NV12Scale(source.data(), width, source.data() + yBytes, width, width, height,
                                       buffer.data, width, buffer.data + yBytes, width, width, height, libyuv::kFilterBilinear);
            auto copyEnd = std::chrono::steady_clock::now();
            buffer.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
            auto end = std::chrono::steady_clock::now();
            assert(ret == 0);
            buffer.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
            assert(!memcmp(source.data(), buffer.data, bytes));
            assert(std::all_of(buffer.data + bytes, buffer.data + bytes + guard, [](uint8_t value) { return value == 0xa5; }));
            buffer.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
            if (trial >= 4) { totals[index].push_back(us(start, end)); copies[index].push_back(us(copyStart, copyEnd)); }
        }
    }
    for (unsigned i = 0; i < 2; ++i) {
        auto median = [](auto values) { std::sort(values.begin(), values.end()); assert(values.size() == 20); return (values[9] + values[10]) / 2; };
        printf("%s NV12 copy_median_us=%lld including_sync_median_us=%lld\n", i ? "CACHED" : "WC", median(copies[i]), median(totals[i]));
    }
    cached.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    memcpy(cached.data, source.data(), bytes);
    cached.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    auto faults = [] { rusage usage{}; require(getrusage(RUSAGE_SELF, &usage) == 0, "getrusage"); return usage.ru_minflt; };
    for (unsigned mode = 0; mode < 4; ++mode) {
        std::vector<long long> times, misses;
        for (unsigned trial = 0; trial < 16; ++trial) {
            if (mode & 1) cached.remap();
            if (mode & 2) wc.remap();
            cached.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
            wc.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
            auto before = faults();
            auto start = std::chrono::steady_clock::now();
            int ret = libyuv::NV12Scale(cached.data, width, cached.data + yBytes, width, width, height,
                                       wc.data, width, wc.data + yBytes, width, width, height, libyuv::kFilterBilinear);
            auto end = std::chrono::steady_clock::now();
            auto after = faults();
            wc.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
            cached.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
            assert(ret == 0);
            wc.sync(DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
            assert(!memcmp(source.data(), wc.data, bytes));
            assert(std::all_of(wc.data + bytes, wc.data + bytes + guard, [](uint8_t value) { return value == 0xa5; }));
            wc.sync(DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
            if (trial >= 4) { times.push_back(us(start, end)); misses.push_back(after - before); }
        }
        auto median = [](auto values) { std::sort(values.begin(), values.end()); assert(values.size() == 12); return (values[5] + values[6]) / 2; };
        printf("remap_source=%u remap_destination=%u copy_median_us=%lld minor_faults_median=%lld\n", mode & 1, (mode >> 1) & 1, median(times), median(misses));
    }
    puts("Exact CPU readback and output guards passed; GPU/encoder cache coherence is not tested.");
    return 0;
} catch (const std::exception &e) {
    fprintf(stderr, "%s\n", e.what());
    return 1;
}
