// Fault injection uses private disposable memfds, never sensor or user buffers.
#include "raw-abi-transport.h"
#include "raw-abi-client.h"
#include <dirent.h>
#include <signal.h>
#include <sys/prctl.h>
#include <sys/syscall.h>
#include <sys/wait.h>
#include <linux/filter.h>
#include <linux/seccomp.h>

static unsigned descriptors()
{
    DIR *directory = opendir("/proc/self/fd"); assert(directory);
    unsigned count = 0;
    while (auto *entry = readdir(directory)) if (entry->d_name[0] != '.') ++count;
    closedir(directory); return count;
}

static int faultyWorker(int socket)
{
    rawabi::Request q; std::array<int,2> fds;
    assert(rawabi::receiveRequest(socket, q, fds) == 1);
    auto *bytes = static_cast<volatile uint8_t *>(mmap(nullptr, 4096, PROT_READ | PROT_WRITE, MAP_SHARED, fds[1], 0));
    assert(bytes != MAP_FAILED);
    rawabi::Reply response; response.sequence = q.sequence;
    if (q.sequence == 7) return 0; // Exit during a frame.
    if (q.sequence == 8) raise(SIGSTOP); // Kill must handle a stopped process.
    if (q.sequence == 9 || q.sequence == 13) {
        const auto deadline = std::chrono::steady_clock::now() + std::chrono::milliseconds(q.sequence == 13 ? 2800 : 600);
        while (std::chrono::steady_clock::now() < deadline) { bytes[0] = bytes[0] + 1; usleep(1000); }
        munmap(const_cast<uint8_t *>(bytes), 4096);
        for (int fd : fds) close(fd);
        close(socket); return 0;
    }
    if (q.sequence == 1 || q.sequence == 12) {
        if (q.sequence == 12) response.status = -EINVAL;
        munmap(const_cast<uint8_t *>(bytes), 4096);
        for (int fd : fds) close(fd);
        assert(send(socket, &response, sizeof(response), MSG_NOSIGNAL) == sizeof(response));
        char value; assert(recv(socket, &value, 1, 0) == 0);
        return 0;
    }
    if (q.sequence == 2) ++response.sequence;
    if (q.sequence == 3) response.magicValue ^= 1;
    if (q.sequence == 10) response.status = 1;
    if (q.sequence == 11) ++response.versionValue;
    if (q.sequence == 14) response.status = INT32_MIN;
    if (q.sequence == 6 || q.sequence == 15) {
        std::array<int,16> extra; extra.fill(fds[0]);
        iovec io{&response,sizeof(response)};
        alignas(cmsghdr) char control[CMSG_SPACE(16 * sizeof(int))]{};
        msghdr msg{}; msg.msg_iov = &io; msg.msg_iovlen = 1;
        msg.msg_control = control;
        const unsigned count = q.sequence == 6 ? 1 : 16;
        msg.msg_controllen = CMSG_SPACE(count * sizeof(int));
        auto *c = CMSG_FIRSTHDR(&msg); c->cmsg_level = SOL_SOCKET; c->cmsg_type = SCM_RIGHTS;
        c->cmsg_len = CMSG_LEN(count * sizeof(int)); memcpy(CMSG_DATA(c), extra.data(), count * sizeof(int));
        assert(sendmsg(socket, &msg, MSG_NOSIGNAL) == sizeof(response));
    } else {
        std::array<uint8_t,sizeof(response) + 1> payload{}; memcpy(payload.data(), &response, sizeof(response));
        const size_t size = q.sequence == 4 ? sizeof(response) - 1 : q.sequence == 5 ? payload.size() : sizeof(response);
        assert(send(socket, payload.data(), size, MSG_NOSIGNAL) == ssize_t(size));
    }
    // A bad packet does not imply that the worker has relinquished the image.
    for (;;) { bytes[0] = bytes[0] + 1; usleep(1000); }
}

static void deniedSignal(const char *self, const int (&fds)[2], rawabi::Request q)
{
    rawabi::Client client; assert(!client.start(self));
    sock_filter filter[]{
        BPF_STMT(BPF_LD | BPF_W | BPF_ABS, offsetof(seccomp_data,nr)),
        BPF_JUMP(BPF_JMP | BPF_JEQ | BPF_K, SYS_pidfd_send_signal, 0, 1),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ERRNO | EPERM),
        BPF_STMT(BPF_RET | BPF_K, SECCOMP_RET_ALLOW),
    };
    sock_fprog program{static_cast<unsigned short>(std::size(filter)), filter};
    assert(!prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0));
    assert(!prctl(PR_SET_SECCOMP, SECCOMP_MODE_FILTER, &program));
    // Denied SIGKILL leaves a writer alive beyond stop()'s deadline.
    q.sequence = 13;
    auto result = client.render(q, fds, 5);
    assert(result.status == -ETIMEDOUT && !result.quiescent);
    assert(!client.render(q, fds, 1).quiescent);
    // Keep buffers held until natural exit; only this second wait permits fallback.
    assert(client.stop());
}

int main(int argc, char **argv)
{
    if (argc == 2) return faultyWorker(atoi(argv[1]));
    assert(argc == 3);
    const unsigned before = descriptors();
    int in = memfd_create("raw-transport-test-in", MFD_CLOEXEC);
    int out = memfd_create("raw-transport-test-out", MFD_CLOEXEC);
    assert(in >= 0 && out >= 0 && !ftruncate(in,4096) && !ftruncate(out,4096));
    auto *bytes = static_cast<uint8_t *>(mmap(nullptr,4096,PROT_READ | PROT_WRITE,MAP_SHARED,out,0));
    assert(bytes != MAP_FAILED);
    const int fds[]{in,out}; rawabi::Request q;
    for (unsigned repeat = 0; repeat < 3; ++repeat) for (unsigned mode = 1; mode <= 15; ++mode) {
        rawabi::Client client; assert(!client.start(argv[0]));
        q.sequence = mode;
        auto result = client.render(q, fds, mode == 8 || mode == 9 ? 20 : 2000);
        assert(result.quiescent);
        if (mode == 1) assert(result.status == 0);
        else if (mode == 12) assert(result.status == -EINVAL);
        else assert(result.status < 0);
        assert(client.stop());
        memset(bytes,0x5a,4096); usleep(30000);
        assert(std::all_of(bytes,bytes+4096,[](uint8_t value){return value==0x5a;}));
        assert(client.render(q,fds,1).status == -ENOTCONN);
        printf("fault repeat=%u mode=%u status=%d quiescent=1 no_late_writes=1\n",repeat,mode,result.status); fflush(stdout);
    }
    {
        rawabi::Client client; assert(!client.start("/does-not-exist/raw-abi-worker"));
        auto result = client.render(q,fds,2000); assert(result.status < 0 && result.quiescent);
    }
    // Isolate seccomp so it cannot affect subsequent tests or the Android system.
    pid_t test = fork(); assert(test >= 0);
    if (!test) { deniedSignal(argv[0],fds,q); _exit(0); }
    int status; assert(waitpid(test,&status,0) == test && WIFEXITED(status) && WEXITSTATUS(status) == 0);
    munmap(bytes,4096); close(in); close(out);
    // Process/EventDispatcher creates persistent per-thread event descriptors.
    const unsigned initialized = descriptors();
    for (unsigned repeat = 0; repeat < 30; ++repeat) {
        rawabi::Client client; assert(!client.start(argv[0]));
        int fd = memfd_create("raw-fd-leak",MFD_CLOEXEC); assert(fd >= 0 && !ftruncate(fd,4096));
        const int pair[]{fd,fd}; q.sequence = 15;
        assert(client.render(q,pair,2000).quiescent); assert(client.stop()); close(fd);
    }
    assert(descriptors() == initialized);

    int heap = open("/dev/dma_heap/system", O_RDWR | O_CLOEXEC); assert(heap >= 0);
    for (const auto &size : {std::array{1280U,720U,1608U,2U}, std::array{1920U,1080U,2424U,10U}})
    for (unsigned format = 0; format < 2; ++format) for (unsigned pattern = 0; pattern < 4; ++pattern) {
        rawabi::Client client; assert(!client.start(argv[2]));
        q = {}; q.width = size[0]; q.height = size[1]; q.inputStride = size[2]; q.inputOffset = size[3];
        q.outputStride = q.width * (format ? 1 : 4); q.format = format; q.pattern = pattern; q.packed = 1;
        for (unsigned i=0;i<256;++i) { q.blue[i]=i; q.green[i]=255-i; q.red[i]=(i*3)%256; }
        Buffer input(heap,size_t(q.inputStride)*q.height), output(heap,size_t(q.outputStride)*(q.height+q.height/2));
        synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
        for(size_t i=0;i<input.length;++i) input.bytes[i]=(i*7+i/53)%256;
        synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
        std::vector<uint8_t> expected(output.length,0xa5);
        synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
        Old engine; rawabi::render(engine,q,input.bytes,expected.data());
        synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
        const int pair[]{input.fd,output.fd};
        for (unsigned frame = 0; frame < 5; ++frame) {
            q.sequence = frame;
            synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE); memset(output.bytes,0xa5,output.length);
            synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
            auto result = client.render(q,pair,2000); assert(!result.status && result.quiescent);
            synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
            assert(std::equal(expected.begin(),expected.end(),output.bytes));
            synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
        }
        assert(client.stop()); printf("ARM64 transport width=%u height=%u format=%u pattern=%u frames=5 exact=1\n",q.width,q.height,format,pattern);
    }
    close(heap); assert(descriptors() == initialized);
    printf("PASS: timeout/death/malformed/SCM-fds/denied-kill/natural-exit/reuse/exact DMA, fd_before=%u fd_after=%u\n",before,descriptors());
    return 0;
}
