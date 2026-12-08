"""Exercise the production RAW recycling decision and recorded capture completion."""
from pathlib import Path
import subprocess
import tempfile

source = Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp').read_text()
start = source.index('void SimpleCameraData::recycleCaptureBuffer(')
function = source[start:source.index('void SimpleCameraData::conversionInputDone(', start)]
resume_start = source.index('\t\twhile (!data->idleCaptureBuffers_.empty()) {')
resume_end = source.index('\n\t}\n\n\treturn 0;', resume_start)
resume = source[resume_start:resume_end]
assert 'data->idleCaptureBuffers_ = {};' in source
assert 'recycleCaptureBuffer(buffer);' in source
header = r'''
#include <cassert>
#include <queue>
#include <vector>
struct Size { unsigned width, height; };
struct Configuration { Size size; };
struct Stream { Configuration cfg; const Configuration &configuration() const { return cfg; } };
struct FrameBuffer { int id; };
struct Video {
    bool fail = false;
    std::vector<FrameBuffer *> queued;
    int queueBuffer(FrameBuffer *p) { if (fail) return -5; queued.push_back(p); return 0; }
};
struct SimpleCameraData {
    std::vector<Stream> streams_ = {{{4152,3120}}};
    bool swIsp_ = true, rawStream_ = false;
    std::queue<int> conversionQueue_;
    std::queue<FrameBuffer *> idleCaptureBuffers_;
    Video video;
    Video *video_ = &video;
    void recycleCaptureBuffer(FrameBuffer *buffer);
};
'''
body = '\nint resume(SimpleCameraData *data) { int ret;\n' + resume + '\nreturn 0; }\n'
body += r'''
int main() {
    SimpleCameraData d;
    FrameBuffer a{0}, b{1}, c{2};
    d.recycleCaptureBuffer(&a); d.recycleCaptureBuffer(&b); d.recycleCaptureBuffer(&c);
    assert(d.video.queued.empty() && d.idleCaptureBuffers_.size()==3);
    d.conversionQueue_.push(1);
    assert(resume(&d)==0 && d.idleCaptureBuffers_.empty());
    assert(d.video.queued==std::vector<FrameBuffer *>({&a,&b,&c}));
    d.recycleCaptureBuffer(&a); assert(d.video.queued.back()==&a);
    d.conversionQueue_.pop(); d.recycleCaptureBuffer(&b);
    d.video.fail=true;
    assert(resume(&d)==-5 && d.idleCaptureBuffers_.front()==&b);
    d.video.fail=false;
    assert(resume(&d)==0 && d.idleCaptureBuffers_.empty());
    d.streams_[0].cfg.size={1280,720}; d.recycleCaptureBuffer(&c);
    assert(d.idleCaptureBuffers_.empty() && d.video.queued.back()==&c);
    d.streams_[0].cfg.size={4152,3120}; d.rawStream_=true; d.recycleCaptureBuffer(&a);
    assert(d.idleCaptureBuffers_.empty());
    d.rawStream_=false; d.swIsp_=false; d.recycleCaptureBuffer(&b);
    assert(d.idleCaptureBuffers_.empty());
    d.swIsp_=true; d.recycleCaptureBuffer(&c); d.idleCaptureBuffers_={};
    assert(d.idleCaptureBuffers_.empty());
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp = Path(temp)/'check.cpp'; binary=Path(temp)/'check'
    cpp.write_text(header+function+body)
    subprocess.run(['/usr/bin/c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined',str(cpp),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
print('Production recycling/resume logic passed; hardware IRQ behavior requires phone evidence.')
