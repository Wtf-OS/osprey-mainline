// Measure full-buffer READ synchronization without changing the camera runtime.
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <fcntl.h>
#include <unistd.h>
#include <cerrno>
#include <chrono>
#include <cstdio>
#include <cstring>

static bool syncBuffer(int fd, unsigned long long flags) {
    dma_buf_sync operation{};
    operation.flags = flags;
    int result;
    do { result = ioctl(fd, DMA_BUF_IOCTL_SYNC, &operation); }
    while (result < 0 && (errno == EINTR || errno == EAGAIN));
    if (result < 0) std::perror("DMA_BUF_IOCTL_SYNC");
    return result == 0;
}
int main() {
    const size_t length = (size_t(4160) * 3120 * 3 / 2 + 4095) & ~size_t(4095);
    int heap = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC);
    if (heap < 0) { std::perror("heap"); return 1; }
    dma_heap_allocation_data allocation{};
    allocation.len = length;
    allocation.fd_flags = O_RDWR | O_CLOEXEC;
    if (ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation)) {
        std::perror("allocate"); close(heap); return 1;
    }
    close(heap);
    const int fd = allocation.fd;
    void *memory = mmap(nullptr, length, PROT_READ | PROT_WRITE, MAP_SHARED, fd, 0);
    if (memory == MAP_FAILED) { std::perror("mmap"); close(fd); return 1; }
    bool ok = true;
    for (int trial = 0; trial < 12 && ok; ++trial) {
        const int count = trial % 2 + 1;
        ok = syncBuffer(fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
        if (!ok) break;
        std::memset(memory, trial, length);
        ok = syncBuffer(fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
        if (!ok) break;
        const auto start = std::chrono::steady_clock::now();
        for (int i = 0; i < count && ok; ++i)
            ok = syncBuffer(fd, DMA_BUF_SYNC_START | DMA_BUF_SYNC_READ);
        // Touch both ends while the CPU read bracket remains open.
        volatile unsigned char *bytes = static_cast<volatile unsigned char *>(memory);
        ok = ok && bytes[0] == trial && bytes[length - 1] == trial;
        for (int i = 0; i < count && ok; ++i)
            ok = syncBuffer(fd, DMA_BUF_SYNC_END | DMA_BUF_SYNC_READ);
        const auto us = std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now() - start).count();
        std::printf("{\"trial\":%d,\"bytes\":%zu,\"brackets\":%d,\"us\":%lld,\"ok\":%s}\n",
                    trial, length, count, static_cast<long long>(us), ok ? "true" : "false");
    }
    munmap(memory, length);
    close(fd);
    return ok ? 0 : 1;
}
