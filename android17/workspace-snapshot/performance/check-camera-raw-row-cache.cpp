#include <cstdint>
#include <cstdlib>
#if !defined(__ARM_NEON)
// Host bounds test covers ARGB; production NV12 is checked separately on ARM.
static int colourToNv12Fused(const uint8_t*,int,uint8_t*,int,uint8_t*,int,int,int){std::abort();}
#endif
#include "raw-abi-render.h"
#include <linux/dma-buf.h>
struct Buffer{std::vector<uint8_t> data;uint8_t *bytes;size_t length;int fd=0;Buffer(size_t n):data(n,0xa5),bytes(data.data()),length(n){}};
static void synchronize(int,unsigned long long){}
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

int main(){unsigned cases=0;
 for(unsigned width:{4U,8U,16U,24U,1272U,1920U,2552U,4160U})
 for(unsigned height:{2U,6U,12U}) for(unsigned offset:{2U,5U,4096U})
 #if defined(__ARM_NEON)
 for(unsigned format:{0U,1U})
#else
 for(unsigned format:{0U})
#endif
 for(unsigned pattern=0;pattern<4;++pattern){
  if(format==1 && width%8)continue;
  rawabi::Request q;q.width=width;q.height=height;q.pattern=pattern;q.format=format;q.packed=1;q.inputOffset=offset;
  q.inputStride=(offset+width*5/4+16)&~15U;q.outputStride=width*(format?1:4)+16;
  const size_t inputSize=size_t(height-1)*q.inputStride+offset+width*5/4+1;
  const size_t outputSize=size_t(height+(format?height/2:0))*q.outputStride+64;
  Buffer input(inputSize),output(outputSize);assert(rawabi::valid(q,inputSize,outputSize));
  unsigned random=9;for(auto &v:input.data){random=random*1664525+1013904223;v=random>>24;}
  for(unsigned i=0;i<256;++i){q.blue[i]=i*7;q.green[i]=i*5;q.red[i]=i*3;}
  New engine; rawabi::render(engine,q,input.bytes,output.bytes); verify(q,input,output); ++cases;
 }
 printf("Row cache: %u boundary frames including minimal final-row allocation passed\n",cases);
}
