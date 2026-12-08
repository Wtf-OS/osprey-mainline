/* SPDX-License-Identifier: LGPL-2.1-or-later */
#include "jpeg64-protocol.h"
#include "raw-abi-transport.h"
#include <linux/dma-heap.h>
#include <linux/dma-buf.h>
#include <sys/ioctl.h>
#include <sys/mman.h>
#include <cassert>
#include <csignal>
#include <cstdio>
#include <vector>

static void syncBuffer(int fd, uint64_t flags)
{
    dma_buf_sync operation{}; operation.flags = flags;
    int result;
    do { result = ioctl(fd, DMA_BUF_IOCTL_SYNC, &operation); } while (result < 0 && errno == EINTR);
    assert(!result);
}

int main(int argc, char **argv)
{
    if (argc == 2) {
        jpegabi::Request request; std::array<int, 2> received;
        assert(rawabi::receiveRequest(atoi(argv[1]), request, received) == 1);
        raise(SIGSTOP);
        return 3;
    }
    assert(argc == 4);
    jpegabi::Request q;
    q.width = 4152; q.height = 3120; q.yStride = q.uvStride = 4224;
    q.uvOffset = q.yStride * q.height; q.capacity = 24 * 1024 * 1024;
    constexpr size_t inputSize = 19768320;
    assert(jpegabi::valid(q, inputSize, jpegabi::headerBytes + q.capacity));
    auto bad = q; bad.width = 0; assert(!jpegabi::valid(bad, inputSize, jpegabi::headerBytes + q.capacity));
    bad = q; bad.uvOffset = 1; assert(!jpegabi::valid(bad, inputSize, jpegabi::headerBytes + q.capacity));
    bad = q; bad.uvOffset = UINT32_MAX; assert(!jpegabi::valid(bad, inputSize, jpegabi::headerBytes + q.capacity));
    assert(!jpegabi::valid(q, inputSize - 73, jpegabi::headerBytes + q.capacity));
    const int heap = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC); assert(heap >= 0);
    dma_heap_allocation_data allocation{}; allocation.len = inputSize;
    allocation.fd_flags = O_RDWR | O_CLOEXEC;
    assert(!ioctl(heap, DMA_HEAP_IOCTL_ALLOC, &allocation)); close(heap);
    const int input = allocation.fd;
    auto *src = static_cast<uint8_t *>(mmap(nullptr, inputSize, PROT_READ | PROT_WRITE, MAP_SHARED, input, 0));
    assert(src != MAP_FAILED);
    syncBuffer(input, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
    FILE *file = fopen(argv[1], "rb"); assert(file);
    assert(fread(src, 1, inputSize, file) == inputSize); assert(fgetc(file) == EOF); fclose(file);
    syncBuffer(input, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    const size_t outputSize = jpegabi::headerBytes + q.capacity + 16;
    const int output = memfd_create("jpeg64-check", MFD_CLOEXEC | MFD_ALLOW_SEALING); assert(output >= 0);
    assert(!ftruncate(output, outputSize));
    assert(!fcntl(output, F_ADD_SEALS, F_SEAL_GROW | F_SEAL_SHRINK));
    auto *dst = static_cast<uint8_t *>(mmap(nullptr, outputSize, PROT_READ | PROT_WRITE, MAP_SHARED, output, 0));
    assert(dst != MAP_FAILED);
    const int fds[]{input, output};
    std::vector<uint8_t> reference;
    {
        rawabi::ClientT<jpegabi::Request, jpegabi::Reply> client;
        assert(!client.start(argv[2]));
        for (unsigned iteration = 0; iteration < 4; ++iteration) {
            q.sequence = iteration;
            jpegabi::Reply reply;
            const auto start = std::chrono::steady_clock::now();
            const auto result = client.render(q, fds, 3000, &reply);
            assert(result.quiescent && !result.status && reply.encodedBytes > 4 && reply.encodedBytes <= q.capacity);
            const auto us = std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now() - start).count();
            const auto *jpeg = dst + jpegabi::headerBytes;
            assert(jpeg[0] == 0xff && jpeg[1] == 0xd8 && jpeg[reply.encodedBytes - 2] == 0xff && jpeg[reply.encodedBytes - 1] == 0xd9);
            if (reference.empty()) reference.assign(jpeg, jpeg + reply.encodedBytes);
            else assert(reference.size() == reply.encodedBytes && std::equal(reference.begin(), reference.end(), jpeg));
            printf("iteration=%u transport-us=%lld worker-us=%u bytes=%u\n", iteration, (long long)us, reply.workerTimeLow, reply.encodedBytes); fflush(stdout);
        }
        assert(client.stop());
    }
    file = fopen(argv[3], "wb"); assert(file);
    assert(fwrite(reference.data(), 1, reference.size(), file) == reference.size()); assert(!fclose(file));
    {
        syncBuffer(input, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
        for (unsigned row = 0; row < q.height / 2; ++row)
            for (unsigned x = 0; x < q.width; x += 2)
                std::swap(src[q.uvOffset + row * q.uvStride + x], src[q.uvOffset + row * q.uvStride + x + 1]);
        syncBuffer(input, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
        auto request = q; request.swapped = 1;
        rawabi::ClientT<jpegabi::Request, jpegabi::Reply> client; assert(!client.start(argv[2]));
        jpegabi::Reply reply;
        const auto result = client.render(request, fds, 3000, &reply);
        assert(result.quiescent && !result.status && reply.encodedBytes == reference.size());
        assert(std::equal(reference.begin(), reference.end(), dst + jpegabi::headerBytes));
        syncBuffer(input, DMA_BUF_SYNC_START | DMA_BUF_SYNC_WRITE);
        for (unsigned row = 0; row < q.height / 2; ++row)
            for (unsigned x = 0; x < q.width; x += 2)
                std::swap(src[q.uvOffset + row * q.uvStride + x], src[q.uvOffset + row * q.uvStride + x + 1]);
        syncBuffer(input, DMA_BUF_SYNC_END | DMA_BUF_SYNC_WRITE);
    }
    {
        const uint8_t exif[]{'E','x','i','f',0,0,'I','I',42,0,8,0,0,0,0,0,0,0,0,0};
        memcpy(dst, exif, sizeof(exif));
        auto request = q; request.exifBytes = sizeof(exif);
        rawabi::ClientT<jpegabi::Request, jpegabi::Reply> client; assert(!client.start(argv[2]));
        jpegabi::Reply reply;
        const auto result = client.render(request, fds, 3000, &reply);
        assert(result.quiescent && !result.status && reply.encodedBytes <= q.capacity);
        const std::string name = std::string(argv[3]) + ".exif.jpg";
        file = fopen(name.c_str(), "wb"); assert(file);
        assert(fwrite(dst + jpegabi::headerBytes, 1, reply.encodedBytes, file) == reply.encodedBytes);
        assert(!fclose(file));
    }
    for (unsigned failure = 0; failure < 3; ++failure) {
        rawabi::ClientT<jpegabi::Request, jpegabi::Reply> client; assert(!client.start(argv[2]));
        auto request = q;
        if (failure == 0) request.capacity = 64;
        if (failure == 1) request.exifBytes = 65534;
        if (failure == 2) request.uvOffset = UINT32_MAX;
        std::fill(dst + jpegabi::headerBytes, dst + outputSize, 0xa5);
        const auto result = client.render(request, fds, 3000);
        assert(result.quiescent && result.status == (failure == 0 ? -ENOSPC : -EINVAL));
        const size_t untouched = jpegabi::headerBytes + (failure == 0 ? 64 : 0);
        assert(std::all_of(dst + untouched, dst + outputSize, [](uint8_t value) { return value == 0xa5; }));
    }
    {
        rawabi::ClientT<jpegabi::Request, jpegabi::Reply> client; assert(!client.start(argv[0]));
        const auto result = client.render(q, fds, 50);
        assert(result.quiescent && result.status == -ETIMEDOUT);
        std::vector<uint8_t> snapshot(dst, dst + outputSize);
        usleep(100000);
        assert(std::equal(snapshot.begin(), snapshot.end(), dst));
    }
    munmap(dst, outputSize); munmap(src, inputSize); close(output); close(input);
    puts("JPEG64 transport: repeated identical frames, NV21 equivalence, EXIF, bounded output, malformed sizes and stopped-worker timeout passed");
}
