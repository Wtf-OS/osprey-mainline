"""Exercise the preserved rejected RAW-retention patch without editing the worktree."""
from pathlib import Path
import subprocess,tempfile
perf=Path(__file__).resolve().parent
root=Path('/home/debian/osprey-port/libcamera-osprey')
with tempfile.TemporaryDirectory() as tmp:
 tree=Path(tmp);dest=tree/'src/libcamera/pipeline/simple/simple.cpp'
 dest.parent.mkdir(parents=True)
 dest.write_bytes((perf/'raw-reuse-before-simple.cpp').read_bytes())
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-raw-buffer-reuse.patch')],cwd=tree,check=True)
 source=dest.read_text()
def method(signature):
 start=source.index(signature)
 return source[start:source.index('\n}',start)+2]
allocate=method('int SimpleCameraData::allocateCaptureBuffers(')
retain=method('void SimpleCameraData::retainStoppedCaptureBuffers(')
start=method('int SimplePipelineHandler::start(')
stop=method('void SimplePipelineHandler::stopDevice(')
release=method('void SimplePipelineHandler::releaseDevice(')
assert start.index('retainCaptureBuffers_ = false') < start.index('allocateCaptureBuffers(')
assert 'data->sensor_->model() == "s5k3m2" &&' in start
assert 'if (data->rawStream_ || !data->useConversion_ || !data->swIsp_) {' in start
assert 'uint64_t(format.size.width) * format.size.height > 8000000' in start
assert stop.index('video->streamOff()') < stop.index('data->swIsp_->stop()') < stop.index('video->releaseBuffers()') < stop.index('data->retainStoppedCaptureBuffers()')
assert 'data->retainedCaptureBuffers_.clear();' in release and 'data->retainedCapturePlaneSizes_.clear();' in release
code=r"""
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
"""+allocate+'\n'+retain+r"""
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
"""
cpp=perf/'check-camera-raw-buffer-reuse.cpp';cpp.write_text(code)
subprocess.run(['c++','-std=c++20','-O1','-g','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(cpp),'-o','/tmp/check-camera-raw-buffer-reuse'],check=True)
subprocess.run(['/tmp/check-camera-raw-buffer-reuse'],check=True)
with tempfile.TemporaryDirectory() as tmp:
 tree=Path(tmp);dest=tree/'src/libcamera/pipeline/simple/simple.cpp';dest.parent.mkdir(parents=True);dest.write_bytes((perf/'raw-reuse-before-simple.cpp').read_bytes())
 subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-raw-buffer-reuse.patch')],cwd=tree,check=True)
 assert dest.read_text()==source
print('RAW retention methods, count/layout/budget/failure/release cases and source wiring pass')
