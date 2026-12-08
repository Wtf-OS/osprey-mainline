// Compare transient RAW allocation strategies; retain no buffers between rounds.
#include <linux/dma-heap.h>
#include <sys/ioctl.h>
#include <fcntl.h>
#include <unistd.h>
#include <pthread.h>
#include <chrono>
#include <cstdio>

struct Allocation { int heap; int fd = -1; };
static void *allocate(void *opaque)
{
    auto &item = *static_cast<Allocation *>(opaque);
    dma_heap_allocation_data data{};
    data.len = (5200ULL * 3120 + 4095) & ~4095ULL;
    data.fd_flags = O_RDWR | O_CLOEXEC;
    if (ioctl(item.heap, DMA_HEAP_IOCTL_ALLOC, &data) == 0)
        item.fd = data.fd;
    return nullptr;
}
int main()
{
    int heap = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC);
    if (heap < 0) { perror("heap"); return 1; }
    bool ok = true;
    for (int round = 0; round < 16 && ok; ++round) {
        const bool parallel = round % 4 == 1 || round % 4 == 2;
        Allocation items[3]{{heap}, {heap}, {heap}};
        pthread_t workers[3];
        int started = 0;
        const auto begin = std::chrono::steady_clock::now();
        if (parallel) {
            for (int i = 0; i < 3; ++i) {
                if (pthread_create(&workers[i], nullptr, allocate, &items[i])) {
                    ok = false;
                    break;
                }
                ++started;
            }
            for (int i = 0; i < started; ++i)
                if (pthread_join(workers[i], nullptr)) ok = false;
        } else {
            for (auto &item : items) allocate(&item);
        }
        const auto elapsed = std::chrono::duration_cast<std::chrono::microseconds>(
            std::chrono::steady_clock::now() - begin).count();
        for (auto &item : items) {
            if (item.fd < 0) ok = false;
            else close(item.fd);
        }
        printf("round=%d parallel=%d us=%lld ok=%d\n", round, parallel,
               static_cast<long long>(elapsed), ok);
        fflush(stdout);
    }
    close(heap);
    return ok ? 0 : 1;
}
