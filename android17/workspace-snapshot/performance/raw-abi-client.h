// Shared helpers for isolated ARM32 diagnostic clients.
#pragma once
#include "raw-abi-render.h"
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <sys/ioctl.h>
#include <fcntl.h>
static void synchronize(int fd, unsigned long long flags)
{
    dma_buf_sync operation{}; operation.flags = flags;
    int result;
    do { result = ioctl(fd,DMA_BUF_IOCTL_SYNC,&operation); } while (result < 0 && errno == EINTR);
    assert(result == 0);
}

struct Buffer {
    int fd;
    size_t length;
    uint8_t *bytes;
    Buffer(int heap, size_t size) : length((size+4095)&~size_t(4095)) {
        dma_heap_allocation_data data{}; data.len = length; data.fd_flags = O_RDWR|O_CLOEXEC;
        assert(ioctl(heap,DMA_HEAP_IOCTL_ALLOC,&data) == 0);
        fd = data.fd;
        bytes = static_cast<uint8_t *>(mmap(nullptr,length,PROT_READ|PROT_WRITE,MAP_SHARED,fd,0));
        assert(bytes != MAP_FAILED);
    }
    Buffer(const Buffer &) = delete;
    ~Buffer() { munmap(bytes,length); close(fd); }
};

static rawabi::Reply reply(int socket, uint32_t sequence)
{
    rawabi::Reply result;
    ssize_t size;
    do { size = recv(socket,&result,sizeof(result),MSG_TRUNC); } while (size < 0 && errno == EINTR);
    assert(size == sizeof(result) && result.magicValue == rawabi::magic &&
           result.versionValue == rawabi::version && result.sequence == sequence);
    return result;
}

