// ARM32 test client only: does not load or replace the installed camera HAL.
#include "raw-abi-render.h"
#include <linux/dma-buf.h>
#include <linux/dma-heap.h>
#include <sys/ioctl.h>
#include <sys/wait.h>
#include <fcntl.h>
#include <dirent.h>
#include <csignal>

#include "raw-abi-client.h"

static unsigned fdCount(pid_t pid)
{
    char path[64]; snprintf(path,sizeof(path),"/proc/%d/fd",pid);
    DIR *directory = opendir(path); assert(directory);
    unsigned count = 0;
    while (auto *entry = readdir(directory)) if (entry->d_name[0] != '.') ++count;
    closedir(directory); return count;
}

static void tables(rawabi::Request &q)
{
    for (unsigned i=0; i<256; ++i) {
        q.blue[i] = uint8_t(i*7); q.green[i] = uint8_t(i*5); q.red[i] = uint8_t(i*3);
    }
}

static void verify(const rawabi::Request &q, Buffer &input, Buffer &output)
{
    synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
    synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
    Old scalar; scalar.window_.width = q.width;
    scalar.blue_ = q.blue; scalar.green_ = q.green; scalar.red_ = q.red;
    const auto row = [&](unsigned y, uint8_t *destination) {
        const uint8_t *rows[] = {
            input.bytes+size_t(y?y-1:1)*q.inputStride+q.inputOffset,
            input.bytes+size_t(y)*q.inputStride+q.inputOffset,
            input.bytes+size_t(y+1<q.height?y+1:q.height-2)*q.inputStride+q.inputOffset
        };
        switch (q.pattern ^ (y&1)) {
        case 0: scalar.debayer10P_BGBG_BGR888<true,false>(destination,rows); break;
        case 1: scalar.debayer10P_GRGR_BGR888<true,false>(destination,rows); break;
        case 2: scalar.debayer10P_GBGB_BGR888<true,false>(destination,rows); break;
        case 3: scalar.debayer10P_RGRG_BGR888<true,false>(destination,rows); break;
        }
    };
    const auto check = [&](const uint8_t *expected, const uint8_t *actual, size_t bytes) {
        assert(!memcmp(expected,actual,bytes));
        assert(std::all_of(actual+bytes,actual+q.outputStride,[](uint8_t b){return b==0xa5;}));
    };
    std::vector<uint8_t> expected(q.width*4*2);
    if (q.format == 1) {
        std::vector<uint8_t> yPlane(q.width*2),uvPlane(q.width);
        for(unsigned y=0;y<q.height;y+=2) {
            row(y,expected.data());row(y+1,expected.data()+q.width*4);
            colourToNv12Fused(expected.data(),q.width*4,yPlane.data(),q.width,
                              uvPlane.data(),q.width,q.width,2);
            check(yPlane.data(),output.bytes+size_t(y)*q.outputStride,q.width);
            check(yPlane.data()+q.width,output.bytes+size_t(y+1)*q.outputStride,q.width);
            check(uvPlane.data(),output.bytes+(size_t(q.height)+y/2)*q.outputStride,q.width);
        }
    } else {
        for (unsigned y=0;y<q.height;++y) {
            row(y,expected.data());
            check(expected.data(),output.bytes+size_t(y)*q.outputStride,q.width*4);
        }
    }
    const size_t rows = q.height + (q.format ? q.height/2 : 0);
    assert(std::all_of(output.bytes+rows*q.outputStride,output.bytes+output.length,[](uint8_t b){return b==0xa5;}));
    synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
    synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
}

int main(int argc, char **argv)
{
    assert(argc == 2);
    int sockets[2]; assert(!socketpair(AF_UNIX,SOCK_SEQPACKET|SOCK_CLOEXEC,0,sockets));
    timeval timeout{10,0}; assert(!setsockopt(sockets[0],SOL_SOCKET,SO_RCVTIMEO,&timeout,sizeof(timeout)));
    const pid_t child = fork(); assert(child >= 0);
    if (!child) {
        close(sockets[0]); assert(!fcntl(sockets[1],F_SETFD,0));
        char number[16]; snprintf(number,sizeof(number),"%d",sockets[1]);
        execl(argv[1],argv[1],number,nullptr); _exit(127);
    }
    close(sockets[1]); const int socket = sockets[0];
    int heap = open("/dev/dma_heap/system",O_RDWR|O_CLOEXEC); assert(heap >= 0);
    uint32_t sequence = 0;
    rawabi::Request empty; empty.sequence = ++sequence;
    assert(!rawabi::sendRequest(socket,empty,nullptr,0)); assert(reply(socket,sequence).status == -EINVAL);
    const unsigned descriptors = fdCount(child);
    unsigned malformed = 1;
    for (unsigned format : {0U,1U}) for (unsigned width : {1272U,1280U,2552U,4152U}) {
        rawabi::Request q; q.width = width; q.height = width<=1280?720:width==2552?1920:3120;
        q.format=format;q.inputOffset=5;q.inputStride=(width*5/4+8+15)&~15U;
        q.outputStride=(width*(format?1:4)+127)&~127U;tables(q);
        const size_t planeRows=q.height+(format?q.height/2:0);
        Buffer input(heap,size_t(q.inputStride)*q.height),output(heap,size_t(q.outputStride)*planeRows);
        const int fds[]{input.fd,output.fd};
        synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
        uint32_t random = 1;
        for(size_t i=0;i<input.length;++i) { random=random*1664525+1013904223; input.bytes[i]=random>>24; }
        synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
        auto reset = [&] {
            synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
            memset(output.bytes,0xa5,output.length);
            synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
        };
        for(unsigned bad=0;bad<17;++bad) {
            auto invalid = q; invalid.sequence = ++sequence;
            switch(bad) {
            case 0: invalid.magicValue ^= 1; break;
            case 1: invalid.versionValue = 0; break;
            case 2: invalid.width = 0; break;
            case 3: invalid.width = UINT32_MAX; break;
            case 4: invalid.height = 1; break;
            case 5: invalid.height = 3122; break;
            case 6: invalid.inputStride = 0; break;
            case 7: invalid.outputStride = 4; break;
            case 8: invalid.pattern = 4; break;
            case 9: invalid.packed = 2; break;
            case 10: invalid.width = 4160; invalid.height = 3120; break;
            case 11: invalid.outputStride = UINT32_MAX; break;
            case 12: invalid.inputOffset = 0; break;
            case 13: invalid.inputOffset = UINT32_MAX; break;
            case 14: invalid.format = 2; break;
            case 15: invalid.format = 1; invalid.width = 4; break;
            case 16: invalid.format = 1; invalid.outputStride |= 1; break;
            }
            assert(!rawabi::sendRequest(socket,invalid,fds,2));
            assert(reply(socket,sequence).status == -EINVAL); ++malformed;
        }
        // Aliasing the two received descriptors must be rejected before mapping.
        q.sequence = ++sequence;
        const int alias[]{output.fd,output.fd};
        assert(!rawabi::sendRequest(socket,q,alias,2)); assert(reply(socket,sequence).status == -EINVAL); ++malformed;
        for (unsigned count : {0U,1U}) {
            q.sequence = ++sequence;
            assert(!rawabi::sendRequest(socket,q,fds,count)); assert(reply(socket,sequence).status == -EINVAL); ++malformed;
        }
        q.sequence = ++sequence;
        assert(send(socket,&q,sizeof(q)-1,MSG_NOSIGNAL) == sizeof(q)-1);
        assert(reply(socket,sequence).status == -EINVAL); ++malformed;
        for (unsigned kind=0;kind<4;++kind) {
            q.sequence=++sequence;
            std::array<uint8_t,sizeof(q)+1> payload{};memcpy(payload.data(),&q,sizeof(q));
            const size_t size=kind==0?0:kind==1?sizeof(q)+1:kind==2?sizeof(q)-1:sizeof(q);
            iovec io{payload.data(),size};
            alignas(cmsghdr) char control[CMSG_SPACE(3*sizeof(int))]{};
            const unsigned count=kind==3?3:2;
            msghdr msg{};msg.msg_iov=&io;msg.msg_iovlen=1;msg.msg_control=control;
            msg.msg_controllen=CMSG_SPACE(count*sizeof(int));
            auto *c=CMSG_FIRSTHDR(&msg);c->cmsg_level=SOL_SOCKET;c->cmsg_type=SCM_RIGHTS;
            c->cmsg_len=CMSG_LEN(count*sizeof(int));
            const int sent[]{input.fd,output.fd,input.fd};memcpy(CMSG_DATA(c),sent,count*sizeof(int));
            assert(sendmsg(socket,&msg,MSG_NOSIGNAL)==ssize_t(size));
            assert(reply(socket,size?q.sequence:0).status==-EINVAL);++malformed;
        }
        // A correctly sized regular memfd is not a DMA buffer.
        const int regular=memfd_create("raw-abi-invalid",MFD_CLOEXEC);assert(regular>=0);
        assert(!ftruncate(regular,input.length));q.sequence=++sequence;
        const int nonDma[]{regular,output.fd};
        assert(!rawabi::sendRequest(socket,q,nonDma,2));
        assert(reply(socket,sequence).status==-ENOTTY);++malformed;close(regular);
        // Repeated rejected FD-bearing packets must not leak descriptors in ARM64.
        for (unsigned i=0;i<40;++i) {
            auto invalid=q; invalid.sequence=++sequence; invalid.packed=2;
            assert(!rawabi::sendRequest(socket,invalid,fds,2)); assert(reply(socket,sequence).status==-EINVAL); ++malformed;
        }
        assert(fdCount(child)==descriptors);
        if(width==1280) {
            auto small=q;
            for(unsigned smallWidth:{8U,16U,24U})for(unsigned smallHeight:{2U,6U,10U,12U})
            for(unsigned pattern=0;pattern<4;++pattern)for(unsigned packed=0;packed<2;++packed) {
                small.width=smallWidth;small.height=smallHeight;
                small.pattern=pattern;small.packed=packed;small.sequence=++sequence;reset();
                assert(!rawabi::sendRequest(socket,small,fds,2));assert(reply(socket,sequence).status==0);
                // Unused rows remain the initialized sentinel as well.
                verify(small,input,output);
            }
        }
        for(unsigned round=0;round<6;++round)for(unsigned order=0;order<3;++order) {
            unsigned mode=(round+order)%3; q.packed=mode==2; q.sequence=++sequence;reset();
            auto begin=std::chrono::steady_clock::now();uint64_t worker=0;
            if(!mode) {
                synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
                synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
                Old engine;rawabi::render(engine,q,input.bytes,output.bytes);
                synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
                synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
            } else {
                assert(!rawabi::sendRequest(socket,q,fds,2));auto result=reply(socket,sequence);assert(!result.status);
                worker=(uint64_t(result.workerTimeHigh)<<32)|result.workerTimeLow;
            }
            auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-begin).count();
            verify(q,input,output);
            printf("format=%u width=%u round=%u mode=%u total_us=%lld worker_us=%llu output_bytes=%zu\n",format,width,round,mode,(long long)us,(unsigned long long)worker,planeRows*q.outputStride);fflush(stdout);
        }
        assert(fdCount(child)==descriptors);
    }
    close(heap); close(socket);
    int status=0;assert(waitpid(child,&status,0)==child && WIFEXITED(status) && WEXITSTATUS(status)==0);
    printf("Cross-ABI DMA pixels/padding, four mosaics, %u malformed requests, FD cleanup and EOF shutdown passed\n",malformed);
}
