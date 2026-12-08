"""Exercise the production completion guard with success and early-return failures."""
from pathlib import Path
import subprocess
import tempfile

base=Path('/home/debian/osprey-port/libcamera-osprey')
source=(base/'src/libcamera/software_isp/debayer_cpu.cpp').read_text()
begin=source.index('\tauto complete = utils::scope_exit{')
end=source.index('\n\t} };',begin)+len('\n\t} };')
guard=source[begin:end]
assert source.index('stats_->startFrame(frame);',source.index('void DebayerCpu::process')) < begin
assert begin < source.index('MappedFrameBuffer in(',begin)
stats=(base/'src/libcamera/software_isp/swstats_cpu.cpp').read_text()
assert 'bool valid = frameValid && frame % kStatPerNumFrames == 0;' in stats
code=r'''
#include <cassert>
#include <vector>
#include <libcamera/base/utils.h>
using namespace libcamera;
std::vector<int> events;
struct FrameMetadata { enum { FrameError=1 }; int status=0; };
struct Sync { void clear() { events.push_back(1); } };
struct Bench { void finishFrame() { assert(events.back()==1); events.push_back(2); } };
struct Stats { bool valid=true; void finishFrame(int,int,bool v) { assert(events.back()==2); valid=v; events.push_back(3); } };
struct Signal { int id; void emit(int) { assert(events.back()==id-1); events.push_back(id); } };
struct Mapping { ~Mapping() { events.push_back(0); } };
void process(int failure, Stats &stats) {
    Sync dmaSyncers; Bench bench_; auto *stats_=&stats;
    Signal outputBufferReady{4},inputBufferReady{5};
    FrameMetadata metadata; int frame=7,output=10,input=11;
''' + guard + r'''
    Mapping inputMap,outputMap;
    if(failure==1) { metadata.status=FrameMetadata::FrameError; return; }
    if(failure==2) { metadata.status=FrameMetadata::FrameError; return; }
    if(failure==3) metadata.status=FrameMetadata::FrameError;
}
int main() {
 for(int failure:{0,1,2,3}) {
    events.clear(); Stats stats;
    process(failure,stats);
    assert(events==std::vector<int>({0,0,1,2,3,4,5}));
    assert(stats.valid==(failure==0));
 }
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'check.cpp';binary=Path(temp)/'check';cpp.write_text(code)
    subprocess.run(['/usr/bin/c++','-std=c++20','-O1','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined','-DLIBCAMERA_BASE_PRIVATE',
                    '-I'+str(base/'include'),str(cpp),'-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
print('Production scope_exit: success/early errors return both buffers once, after unmap/DMA end; failed stats invalid.')
