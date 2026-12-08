from pathlib import Path
import subprocess
import tempfile

base=Path('/home/debian/osprey-port/libcamera-osprey')
source=(base/'src/android/camera_device.cpp').read_text()
begin=source.index('\t/* A completed request can still contain a failed or cancelled frame. */')
end=source.index('\n\t/*',begin+4)
block=source[begin:end]
code=r'''
#include <cassert>
#include <map>
#include <vector>
struct FrameMetadata { enum { FrameSuccess=0, FrameError=1, FrameCancelled=2 }; int status; };
struct FrameBuffer { FrameMetadata value; const FrameMetadata &metadata() const { return value; } };
struct Stream { int id; Stream *stream(){return this;} };
struct Buffer { Stream *stream; int status=0; };
struct Camera3RequestDescriptor { enum class Status { Error }; std::vector<Buffer> buffers_; std::map<Stream *,int> pendingStreamsToProcess_; };
struct Request { std::map<Stream *,FrameBuffer *> frames; FrameBuffer *findBuffer(Stream *s){return frames.count(s)?frames.at(s):nullptr;} };
int errors=0;
void setBufferStatus(Buffer &b,Camera3RequestDescriptor::Status){ b.status=1;errors++; }
void check(Camera3RequestDescriptor *descriptor,Request *request) {
''' + block + r'''
}
int main() {
 Stream a{0},b{1},c{2},d{3};FrameBuffer good{{0}},failed{{1}},cancelled{{2}};
 Camera3RequestDescriptor descriptor;
 descriptor.buffers_={{&a},{&b},{&c},{&d}};
 descriptor.pendingStreamsToProcess_={{&a,0},{&b,0},{&c,0}};
 Request request{{{&a,&good},{&b,&failed},{&d,&cancelled}}};
 check(&descriptor,&request);
 assert(errors==3 && descriptor.pendingStreamsToProcess_.size()==1);
 assert(descriptor.pendingStreamsToProcess_.count(&a)==1);
 assert(descriptor.buffers_[0].status==0);
 for(int i=1;i<4;++i) assert(descriptor.buffers_[i].status==1);
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'check.cpp';binary=Path(temp)/'check';cpp.write_text(code)
    subprocess.run(['/usr/bin/c++','-std=c++20','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined',str(cpp),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
print('Actual frame-status loop: success preserved; failed/cancelled/missing frames rejected before postprocessing.')
