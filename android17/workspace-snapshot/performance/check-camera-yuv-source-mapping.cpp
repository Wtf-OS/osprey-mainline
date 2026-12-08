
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
	std::optional<MappedFrameBuffer> temporaryMapping;
	const MappedFrameBuffer *sourceMapped;
	/* Only CameraStream-owned buffers persist across requests in this configuration. */
	const bool persistent = streamBuffer->request &&
		std::any_of(streamBuffer->request->buffers_.begin(), streamBuffer->request->buffers_.end(),
			    [&](const auto &buffer) { return buffer.internalBuffer == &source; });
	if (persistent) {
		auto [it, inserted] = sourceMappings_.try_emplace(&source, &source, MappedFrameBuffer::MapFlag::Read);
		(void)inserted;
		sourceMapped = &it->second;
		if (!sourceMapped->isValid()) {
			sourceMappings_.erase(it);
			sourceMapped = nullptr;
		}
	} else {
		temporaryMapping.emplace(&source, MappedFrameBuffer::MapFlag::Read);
		sourceMapped = &*temporaryMapping;
	}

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
