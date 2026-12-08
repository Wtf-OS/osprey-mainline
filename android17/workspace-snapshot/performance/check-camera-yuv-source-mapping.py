"""Check the archived rejected source-mapping candidate, without applying it to runtime."""
from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
old = (perf/'yuv-mapping-before-post_processor_yuv.cpp').read_text()
with tempfile.TemporaryDirectory() as directory:
    root = Path(directory)
    for name in ['post_processor_yuv.cpp', 'post_processor_yuv.h']:
        file = root/'src/android/yuv'/name
        file.parent.mkdir(parents=True, exist_ok=True)
        file.write_bytes((perf/('yuv-mapping-before-' + name)).read_bytes())
    subprocess.run(['patch','--batch','-p1','-d',str(root)], input=(perf/'camera-yuv-source-mapping-rejected.patch').read_bytes(), check=True)
    source = (root/'src/android/yuv/post_processor_yuv.cpp').read_text()
method = 'void PostProcessorYuv::process('
before = old[old.index(method):]
after = source[source.index(method):]
start = after.index('\tstd::optional<MappedFrameBuffer> temporaryMapping;')
end = after.index('\tif (!sourceMapped || !sourceMapped->isValid())', start)
assert before[:before.index('\tconst MappedFrameBuffer sourceMapped(')] == after[:start]
old_error = before[before.index('\tif (!sourceMapped.isValid())'):before.index('\tint ret = libyuv::NV12Scale(')]
assert old_error.replace('!sourceMapped.isValid()', '!sourceMapped || !sourceMapped->isValid()') == after[end:after.index('\tint ret = libyuv::NV12Scale(')]
assert before[before.index('\tint ret = libyuv::NV12Scale('):].replace('sourceMapped.planes()', 'sourceMapped->planes()') == after[after.index('\tint ret = libyuv::NV12Scale('):]
assert source.count('sourceMappings_.clear();') == 1
assert source.index('sourceMappings_.clear();') < source.index('if (inCfg.pixelFormat != outCfg.pixelFormat)')
code = r'''
#include <algorithm>
#include <array>
#include <cassert>
#include <cstdio>
#include <map>
#include <optional>
#include <vector>
struct FrameBuffer { std::array<unsigned char,8>*data;bool valid=true; };
struct MappedFrameBuffer {
 enum class MapFlag {Read};
 inline static int created=0,live=0;
 const unsigned char*data;bool valid;
 MappedFrameBuffer(const FrameBuffer*buffer,MapFlag):data(buffer->data->data()),valid(buffer->valid){created++;live++;}
 ~MappedFrameBuffer(){live--;}
 MappedFrameBuffer(const MappedFrameBuffer&)=delete;
 bool isValid()const{return valid;}
};
struct StreamBuffer;
struct Request {std::vector<StreamBuffer>buffers_;};
struct StreamBuffer {const FrameBuffer*srcBuffer=nullptr;Request*request=nullptr;const FrameBuffer*internalBuffer=nullptr;};
struct Processor {
 std::map<const FrameBuffer*,MappedFrameBuffer> sourceMappings_;
 std::vector<unsigned char>read(StreamBuffer*streamBuffer){
  const FrameBuffer&source=*streamBuffer->srcBuffer;
''' + after[start:end] + r'''
  if(!sourceMapped||!sourceMapped->isValid())return {};
  return {sourceMapped->data,sourceMapped->data+8};
 }
 void configure(){sourceMappings_.clear();}
};
int main(){
 std::array<unsigned char,8>a{1,2,3,4,5,6,7,8},b{8,7,6,5,4,3,2,1};
 FrameBuffer first{&a},second{&b};
 {
  Processor p;Request request{{{nullptr,nullptr,&second},{nullptr,nullptr,&first}}};StreamBuffer stream{&first,&request,nullptr};
  int before=MappedFrameBuffer::created;
  assert(p.read(&stream)==std::vector<unsigned char>(a.begin(),a.end()));
  a[0]=42;assert(p.read(&stream)[0]==42);
  assert(MappedFrameBuffer::created==before+1&&p.sourceMappings_.size()==1);
  stream.srcBuffer=&second;assert(p.read(&stream)[0]==8);assert(p.sourceMappings_.size()==2);
  p.configure();assert(p.sourceMappings_.empty()&&MappedFrameBuffer::live==0);
 }
 {
  Processor p;Request request{{{nullptr,nullptr,&first}}};StreamBuffer stream{&first,&request,nullptr};
  assert(p.read(&stream)[0]==42);
  request.buffers_[0].internalBuffer=nullptr;first.data=&b;
  int before=MappedFrameBuffer::created;
  assert(p.read(&stream)[0]==8&&p.read(&stream)[0]==8);
  assert(MappedFrameBuffer::created==before+2&&p.sourceMappings_.size()==1);
  stream.request=nullptr;assert(p.read(&stream)[0]==8);
  p.configure();first.data=&a;assert(MappedFrameBuffer::live==0);
 }
 {
  Processor p;Request request{{{nullptr,nullptr,&first}}};StreamBuffer stream{&first,&request,nullptr};
  first.valid=false;assert(p.read(&stream).empty()&&p.sourceMappings_.empty());assert(MappedFrameBuffer::live==0);
  first.valid=true;assert(p.read(&stream)[0]==42&&p.sourceMappings_.size()==1);
  stream.srcBuffer=&second;second.valid=false;assert(p.read(&stream).empty());second.valid=true;
 }
 {
  Processor p,q;Request request{{{nullptr,nullptr,&first}}};StreamBuffer stream{&first,&request,nullptr};
  assert(p.read(&stream)[0]==42&&q.read(&stream)[0]==42);assert(MappedFrameBuffer::live==2);
  p.configure();a[0]=99;assert(q.read(&stream)[0]==99&&MappedFrameBuffer::live==1);
 }
 assert(MappedFrameBuffer::live==0);
 puts("Production YUV mapping: pooled reuse/fresh data, transient pointer reuse, failed-map retry, per-worker isolation and configure/destructor release passed");
}
'''
cpp = perf/'check-camera-yuv-source-mapping.cpp'
cpp.write_text(code)
subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(cpp),'-o','/tmp/check-camera-yuv-source-mapping'],check=True)
subprocess.run(['/tmp/check-camera-yuv-source-mapping'],check=True)
