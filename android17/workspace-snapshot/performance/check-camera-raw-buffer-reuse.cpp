
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <memory>
#include <sstream>
#include <utility>
#include <vector>
#define ASSERT(x) assert(x)
#define LOG(a,b) std::ostringstream()
static int live=0, calls=0, nextId=0, failAfter=-1;
struct FrameBuffer { int id=++nextId; FrameBuffer(){++live;} ~FrameBuffer(){--live;} };
struct DmaBufAllocator {
 int exportBuffers(unsigned count,const std::vector<unsigned>&,std::vector<std::unique_ptr<FrameBuffer>>*out){
  ++calls;
  for(unsigned i=0;i<count;++i) {
   if(int(i)==failAfter){out->clear();return -ENOMEM;}
   out->push_back(std::make_unique<FrameBuffer>());
  }
  return count;
 }
};
struct SimpleCameraData {
 unsigned conversionBufferCount_=3;
 bool retainCaptureBuffers_=false;
 std::vector<std::unique_ptr<FrameBuffer>> conversionBuffers_,retainedCaptureBuffers_;
 std::vector<unsigned> retainedCapturePlaneSizes_;
 int allocateCaptureBuffers(DmaBufAllocator&,const std::vector<unsigned>&,bool);
 void retainStoppedCaptureBuffers();
 void release(){retainedCaptureBuffers_.clear();retainedCapturePlaneSizes_.clear();}
};
int SimpleCameraData::allocateCaptureBuffers(DmaBufAllocator &heap,
                                            const std::vector<unsigned int> &sizes,
                                            bool retain)
{
    ASSERT(conversionBuffers_.empty());
    uint64_t frameBytes = 0;
    for (unsigned int size : sizes)
        frameBytes += size;
    // Keep at most one 48 MiB RAW set while this camera client remains open.
    retainCaptureBuffers_ = retain && conversionBufferCount_ == 3 && frameBytes &&
                            frameBytes <= (48ULL * 1024 * 1024) / 3;
    if (retainCaptureBuffers_) {
        if (retainedCapturePlaneSizes_ != sizes ||
            retainedCaptureBuffers_.size() != conversionBufferCount_)
            retainedCaptureBuffers_.clear();
        retainedCapturePlaneSizes_ = sizes;
        if (!retainedCaptureBuffers_.empty()) {
            conversionBuffers_ = std::move(retainedCaptureBuffers_);
            LOG(SimplePipeline, Info) << "Osprey reused RAW buffers bytes="
                                      << frameBytes * conversionBufferCount_;
            return conversionBufferCount_;
        }
    } else if (frameBytes > 4 * 1024 * 1024) {
        retainedCaptureBuffers_.clear();
        retainedCapturePlaneSizes_.clear();
    }
    return heap.exportBuffers(conversionBufferCount_, sizes, &conversionBuffers_);
}
void SimpleCameraData::retainStoppedCaptureBuffers()
{
    if (retainCaptureBuffers_ && conversionBuffers_.size() == conversionBufferCount_)
        retainedCaptureBuffers_ = std::move(conversionBuffers_);
    conversionBuffers_.clear();
}
int main(){
 DmaBufAllocator heap;SimpleCameraData data;
 const std::vector<unsigned> raw={5200*3120},preview={1600*720},other={8*1024*1024,8*1024*1024};
 assert(data.allocateCaptureBuffers(heap,raw,true)==3&&calls==1&&live==3&&data.retainCaptureBuffers_);
 const int original=data.conversionBuffers_[0]->id;
 data.retainStoppedCaptureBuffers();assert(data.conversionBuffers_.empty()&&data.retainedCaptureBuffers_.size()==3);
 data.conversionBufferCount_=4;
 assert(data.allocateCaptureBuffers(heap,preview,false)==4&&calls==2&&live==7);
 data.retainStoppedCaptureBuffers();assert(live==3);
 data.conversionBufferCount_=3;
 assert(data.allocateCaptureBuffers(heap,raw,true)==3&&calls==2&&live==3&&data.conversionBuffers_[0]->id==original);
 data.retainStoppedCaptureBuffers();
 assert(data.allocateCaptureBuffers(heap,other,true)==3&&calls==3&&live==3);
 assert(data.conversionBuffers_[0]->id!=original);data.retainStoppedCaptureBuffers();
 // Different plane layout with identical total bytes must not reuse the prior FDs.
 assert(data.allocateCaptureBuffers(heap,{16*1024*1024},true)==3&&calls==4&&live==3);
 data.retainStoppedCaptureBuffers();
 data.conversionBufferCount_=2;
 assert(data.allocateCaptureBuffers(heap,raw,true)==2&&calls==5&&live==2&&!data.retainCaptureBuffers_);
 data.retainStoppedCaptureBuffers();assert(live==0);
 data.conversionBufferCount_=3;
 assert(data.allocateCaptureBuffers(heap,raw,true)==3);data.retainStoppedCaptureBuffers();assert(live==3);
 assert(data.allocateCaptureBuffers(heap,{16*1024*1024+1},true)==3&&!data.retainCaptureBuffers_&&live==3);
 data.retainStoppedCaptureBuffers();assert(live==0);
 // Allocation failure after a partial set cannot leave a retained partial set.
 failAfter=1;assert(data.allocateCaptureBuffers(heap,raw,true)==-ENOMEM&&live==0);
 data.retainStoppedCaptureBuffers();assert(data.retainedCaptureBuffers_.empty());failAfter=-1;
 assert(data.allocateCaptureBuffers(heap,raw,true)==3);data.retainStoppedCaptureBuffers();data.release();assert(live==0&&data.retainedCapturePlaneSizes_.empty());
 data.release();data.retainStoppedCaptureBuffers();assert(live==0);
 assert(data.allocateCaptureBuffers(heap,raw,false)==3&&!data.retainCaptureBuffers_);data.retainStoppedCaptureBuffers();assert(live==0);
 // Warm reuse over repeated preview/capture transitions stays bounded.
 for(int i=0;i<20;++i){assert(data.allocateCaptureBuffers(heap,raw,true)==3);data.retainStoppedCaptureBuffers();assert(live==3);assert(data.allocateCaptureBuffers(heap,preview,false)==3);data.retainStoppedCaptureBuffers();assert(live==3);}
 data.release();assert(live==0);
}
