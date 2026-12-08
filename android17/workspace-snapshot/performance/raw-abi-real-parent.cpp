// Compare an actual, production-captured RAW/LUT/NV12 triplet; not a camera HAL.
#include "raw-abi-client.h"
#include "raw-abi-transport.h"
#include <fstream>
#include <sys/wait.h>

static size_t fileSize(std::ifstream &file, size_t maximum)
{
    file.seekg(0,std::ios::end); const auto length=file.tellg();
    assert(length>0 && length<=std::streampos(maximum));file.seekg(0);
    return size_t(length);
}

int main(int argc,char **argv)
{
    assert(argc==5);
    std::ifstream params(argv[2],std::ios::binary),raw(argv[3],std::ios::binary),ref(argv[4],std::ios::binary);
    rawabi::Request q;params.read(reinterpret_cast<char *>(&q),sizeof(q));
    assert(params.gcount()==sizeof(q) && params.peek()==std::char_traits<char>::eof());
    const size_t rawBytes=fileSize(raw,32*1024*1024),referenceBytes=fileSize(ref,64*1024*1024);
    assert(q.format==1 && rawabi::valid(q,rawBytes,referenceBytes));
    assert(referenceBytes==size_t(q.outputStride)*(q.height+q.height/2));
    std::vector<uint8_t> reference(referenceBytes);ref.read(reinterpret_cast<char *>(reference.data()),reference.size());
    assert(ref.gcount()==std::streamsize(reference.size()));
    int heap=open("/dev/dma_heap/system",O_RDWR|O_CLOEXEC);assert(heap>=0);
    Buffer input(heap,rawBytes),output(heap,referenceBytes);
    synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
    memset(input.bytes,0,input.length);raw.read(reinterpret_cast<char *>(input.bytes),rawBytes);assert(raw.gcount()==std::streamsize(rawBytes));
    synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
    params.close();raw.close();ref.close();
    rawabi::Client client; assert(!client.start(argv[1]));
    const int fds[]{input.fd,output.fd};
    for(unsigned round=0;round<6;++round)for(unsigned order=0;order<3;++order) {
        const unsigned mode=(round+order)%3;q.sequence=round*3+order+1;q.packed=mode==2;
        synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
        memset(output.bytes,0xa5,output.length);memcpy(output.bytes,reference.data(),referenceBytes);
        // Preserve only production padding; poison every active sample before rendering.
        for(unsigned row=0;row<q.height+q.height/2;++row)
            for(unsigned col=0;col<q.width;++col)output.bytes[size_t(row)*q.outputStride+col]^=0xff;
        synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
        auto begin=std::chrono::steady_clock::now();uint64_t workerTime=0;
        if(!mode) {
            synchronize(input.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
            synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_WRITE);
            Old engine;rawabi::render(engine,q,input.bytes,output.bytes);
            synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_WRITE);
            synchronize(input.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
        } else {
            rawabi::Reply result; const auto status = client.render(q,fds,2000,&result);
            assert(!status.status && status.quiescent);
            workerTime=(uint64_t(result.workerTimeHigh)<<32)|result.workerTimeLow;
        }
        const auto us=std::chrono::duration_cast<std::chrono::microseconds>(std::chrono::steady_clock::now()-begin).count();
        synchronize(output.fd,DMA_BUF_SYNC_START|DMA_BUF_SYNC_READ);
        const auto mismatch=std::mismatch(reference.begin(),reference.end(),output.bytes);
        if(mismatch.first!=reference.end()) {
            const size_t offset=mismatch.first-reference.begin();
            fprintf(stderr,"Production reference mismatch mode=%u byte=%zu expected=%u actual=%u\n",mode,offset,*mismatch.first,*mismatch.second);
            synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
            assert(client.stop());close(heap);
            return 3;
        }
        assert(std::all_of(output.bytes+referenceBytes,output.bytes+output.length,[](uint8_t v){return v==0xa5;}));
        synchronize(output.fd,DMA_BUF_SYNC_END|DMA_BUF_SYNC_READ);
        printf("real width=%u height=%u round=%u mode=%u total_us=%lld worker_us=%llu exact_bytes=%zu\n",q.width,q.height,round,mode,(long long)us,(unsigned long long)workerTime,referenceBytes);fflush(stdout);
    }
    assert(client.stop());
    close(heap);puts("Actual production RAW/LUT -> NV12 matches in ARM32 and both ARM64 modes, including padding");
}
