"""Exercise the production lens open/close methods and session lifetime wiring."""
from pathlib import Path
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/libcamera-osprey')
source = (root/'src/libcamera/camera_lens.cpp').read_text()
pipeline = (root/'src/libcamera/pipeline/simple/simple.cpp').read_text()

def method(signature):
    start = source.index(signature)
    return source[start:source.index('\n}', start)+2]

def pipeline_method(signature):
    start = pipeline.index(signature)
    return pipeline[start:pipeline.index('\n}', start)+2]

stop = pipeline_method('void SimplePipelineHandler::stopDevice(')
release = pipeline_method('void SimplePipelineHandler::releaseDevice(')
start = pipeline_method('int SimplePipelineHandler::start(')
assert 'focusLens()->close()' not in stop
assert 'focusLens()->close()' in release
assert 'const bool retainedFocus = restoreFocus && lens->isOpen();' in start
assert '(retainedFocus || !lens->setFocusPosition(' in start
assert 'if (!retainedFocus) {' in start
assert start.index('video->streamOn') < start.index('lens->init()')

with tempfile.TemporaryDirectory() as directory:
    tree = Path(directory)
    for rel in ['include/libcamera/internal/camera_lens.h', 'src/libcamera/camera_lens.cpp', 'src/libcamera/pipeline/simple/simple.cpp']:
        destination = tree/rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((perf/('lens-persistent-before-'+destination.name)).read_bytes())
    subprocess.run(['patch', '--batch', '-p1', '-i', str(perf/'camera-lens-persistent.patch')], cwd=tree, check=True)
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-adjacent-window.patch')],cwd=tree,check=True)
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-shorter-settle.patch')],cwd=tree,check=True)
    for rel in ['include/libcamera/internal/camera_lens.h', 'src/libcamera/camera_lens.cpp', 'src/libcamera/pipeline/simple/simple.cpp']:
        assert (tree/rel).read_bytes() == (root/rel).read_bytes(), rel

branch_start = start.index('        const bool retainedFocus =')
branch_end = start.index('            } else {', branch_start)
restore = start[branch_start:branch_end] + '            }\n        }\n'

code = r'''
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <ctime>
#include <memory>
#include <sstream>
#include <string>
#define LOG(a,b) std::ostringstream()
constexpr int MEDIA_ENT_F_LENS=1;
namespace utils { unsigned hex(unsigned value) { return value; } }
struct MediaEntity { unsigned kind=MEDIA_ENT_F_LENS; unsigned function() const { return kind; } };
static int opens=0, live=0, openError=0, validationError=0, validations=0;
struct V4L2Subdevice {
 bool opened=false;
 explicit V4L2Subdevice(const MediaEntity*){}
 ~V4L2Subdevice(){if(opened)--live;}
 int open(){++opens;if(openError)return openError;opened=true;++live;return 0;}
 bool isOpen() const{return opened;}
 std::string model() const{return "ak7345";}
};
struct CameraLens {
 const MediaEntity *entity_;std::unique_ptr<V4L2Subdevice> subdev_;std::string model_;
 int moves=0, moveError=0;
 explicit CameraLens(const MediaEntity*entity):entity_(entity){}
 int init();void close();bool isOpen() const;
 int setFocusPosition(int){++moves;return moveError;}
 int validateLensDriver(){++validations;return validationError;}
};
''' + '\n'.join(method(s) for s in ['void CameraLens::close()', 'bool CameraLens::isOpen() const', 'int CameraLens::init()']) + r'''
namespace controls {constexpr int AfStateFocused=2;}
static int fakeClock(clockid_t,timespec *t){t->tv_sec=1;t->tv_nsec=0;return 0;}
#define clock_gettime fakeClock
struct Data {int focusState_=0,focusBestPosition_=192;uint64_t focusCaptureValidAfter_=0;};
void restoreLens(CameraLens *lens,Data *data,bool restoreFocus){
''' + restore + r'''
}
int main(){
 MediaEntity entity;
 {CameraLens lens(&entity);assert(!lens.isOpen());assert(!lens.init());assert(live==1&&opens==1&&validations==1);
  assert(!lens.init());assert(live==1&&opens==1&&validations==1);
  lens.close();assert(!lens.isOpen()&&live==0);lens.close();assert(live==0);
  assert(!lens.init());assert(opens==2&&live==1);}
 assert(live==0);
 {CameraLens lens(&entity);openError=-EIO;assert(lens.init()==-EIO&&!lens.isOpen()&&live==0);
  openError=0;assert(!lens.init()&&lens.isOpen()&&live==1);}
 assert(live==0);
 {CameraLens lens(&entity);validationError=-EINVAL;assert(lens.init()==-EINVAL&&!lens.isOpen()&&live==0);
  validationError=0;assert(!lens.init()&&lens.isOpen()&&live==1);}
 assert(live==0);
 {entity.kind=0;CameraLens lens(&entity);const int before=opens;assert(lens.init()==-EINVAL&&!lens.isOpen()&&opens==before);}
 assert(live==0);
 entity.kind=MEDIA_ENT_F_LENS;
 {CameraLens lens(&entity);Data data;restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==1&&data.focusCaptureValidAfter_==1150000000);
  data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==1&&data.focusCaptureValidAfter_==0);
  lens.close();data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==2&&lens.moves==2&&data.focusCaptureValidAfter_==1150000000);
  lens.close();lens.moveError=-EIO;data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==0&&data.focusCaptureValidAfter_==0);
  lens.close();openError=-EIO;data={};restoreLens(&lens,&data,true);
  assert(data.focusState_==0&&data.focusCaptureValidAfter_==0);openError=0;
 }
 assert(live==0);
}
'''
cpp = perf/'check-camera-lens-session.cpp'
cpp.write_text(code)
subprocess.run(['c++', '-std=c++20', '-Wall', '-Wextra', '-Werror', '-fsanitize=address,undefined', str(cpp), '-o', '/tmp/check-camera-lens-session'], check=True)
subprocess.run(['/tmp/check-camera-lens-session'], check=True)
print('Production lens methods: idempotence, close/reopen, destructor, open/validation failures and invalid entity passed; pipeline lifetime wiring checked.')
