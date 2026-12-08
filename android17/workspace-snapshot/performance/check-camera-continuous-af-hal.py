from pathlib import Path
import subprocess
import tempfile

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
source = (base/'libcamera-osprey/src/android/camera_device.cpp').read_text()
caps = (base/'libcamera-osprey/src/android/camera_capabilities.cpp').read_text()
with tempfile.TemporaryDirectory() as directory:
    tree = Path(directory)
    for rel in ['src/android/camera_device.cpp', 'src/android/camera_capabilities.cpp',
                'src/libcamera/pipeline/simple/simple.cpp']:
        destination = tree/rel
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((perf/('video-af-before-'+destination.name)).read_bytes())
    subprocess.run(['patch', '--batch', '-p1', '-i', str(perf/'camera-video-af.patch')],
                   cwd=tree, check=True)
    assert (tree/'src/libcamera/pipeline/simple/simple.cpp').read_bytes() == (perf/'af-prominence-before-simple.cpp').read_bytes()
    subprocess.run(['patch', '--batch', '-p1', '-i', str(perf/'camera-af-local-prominence.patch')],
                   cwd=tree, check=True)
    assert (tree/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'af-exposure-before-simple.cpp').read_bytes()
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-exposure-local-restart.patch')],cwd=tree,check=True)
    assert (tree/'src/libcamera/pipeline/simple/simple.cpp').read_bytes()==(perf/'lens-persistent-before-simple.cpp').read_bytes()
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-lens-persistent-backend.patch')],cwd=tree,check=True)
    subprocess.run(['patch','--batch','-p1','-i',str(perf/'camera-af-adjacent-window.patch')],cwd=tree,check=True)
    for rel in ['src/android/camera_device.cpp', 'src/android/camera_capabilities.cpp',
                'src/libcamera/pipeline/simple/simple.cpp']:
        assert (tree/rel).read_bytes() == (base/'libcamera-osprey'/rel).read_bytes(), rel

def block(text, anchor):
    a = text.index(anchor)
    first = text.index('{', a)
    depth, b = 1, first + 1
    while depth:
        depth += (text[b] == '{') - (text[b] == '}')
        b += 1
    return text[a:b]

translate = block(source, '    if (camera_->controls().count(&controls::AfMode)) {')
a = source.index('    const int afMode = metadata.get(controls::AfMode)')
b = source.index('    if (camera_->controls().count(&controls::AfWindows)) {', a)
render = source[a:b]
a = caps.index('\tstd::vector<uint8_t> availableAfModes =')
b = caps.index('\tstaticMetadata_->addEntry(ANDROID_CONTROL_AF_AVAILABLE_MODES', a)
available = caps[a:b]
a = caps.index('\tif (camera_->controls().count(&controls::AfMode)', caps.index('CameraCapabilities::requestTemplateVideo()'))
b = caps.index('\n\t/*', a)
video_default = caps[a:b]
# These unrelated result fields must remain exactly as before the AF change.
old = (perf/'continuous-af-before-camera_device.cpp').read_text()
for marker, end in [('    if (camera_->controls().count(&controls::AfWindows)) {', '\n\tvalue = ANDROID_CONTROL_AWB_LOCK_OFF;')]:
    original = old[old.index(marker, old.index('CameraDevice::getResultMetadata(')):]
    original = original[:original.index(end)]
    assert source.count(original) == 1

code = r'''
#include <algorithm>
#include <cassert>
#include <cerrno>
#include <cstdint>
#include <cstdio>
#include <map>
#include <optional>
#include <vector>
#include <system/camera_metadata_tags.h>
struct Key {int id;};
namespace controls {
enum{AfModeManual=0,AfModeAuto=1,AfModeContinuous=2};
enum{AfStateIdle=0,AfStateScanning=1,AfStateFocused=2,AfStateFailed=3};
enum{AfPauseImmediate=0,AfPauseDeferred=1,AfPauseResume=2};
enum{AfPauseStateRunning=0,AfPauseStatePausing=1,AfPauseStatePaused=2};
enum{AfTriggerStart=0,AfTriggerCancel=1};
constexpr Key AfMode{0},AfPause{1},AfTrigger{2},AfState{3},AfPauseState{4};
}
struct Value {int value;template<typename T>T get()const{return value;}};
struct Info {int value;Value max()const{return {value};}};
using InfoMap=std::map<const Key*,Info>;
struct Camera {
 InfoMap map;
 Camera(bool lens,bool pause,int maximum=2){if(lens)map[&controls::AfMode]={maximum};if(pause)map[&controls::AfPause]={2};}
 const InfoMap&controls()const{return map;}
};
struct Entry {size_t count;struct{const uint8_t*u8;}data;};
struct Settings {
 std::map<int,std::vector<uint8_t>>data;
 bool getEntry(int key,Entry*out)const {auto it=data.find(key);if(it==data.end())return false;*out={it->second.size(),{it->second.data()}};return true;}
};
struct ControlList {
 std::map<int,int>data;
 void set(Key key,int value){data[key.id]=value;}
 std::optional<int>get(Key key)const {auto it=data.find(key.id);if(it==data.end())return {};return it->second;}
};
struct Result {
 std::map<int,uint8_t>data;
 void addEntry(int key,uint8_t value){data[key]=value;}
 void updateEntry(int key,uint8_t value){data[key]=value;}
};
static int translate(Camera*camera_,const Settings&settings,ControlList&controls){Entry entry;
''' + translate + r'''
 return 0;
}
static Result render(Camera*camera_,const ControlList&metadata,const Settings&settings){
 Entry entry;uint8_t value;Result result;Result*resultMetadata=&result;
''' + render + r'''
 return result;
}
static std::vector<uint8_t> available(const InfoMap&controlsInfo){
''' + available + r'''
 return availableAfModes;
}
static int videoDefault(Camera*camera_) {
 Result result;Result*previewTemplate=&result;
 previewTemplate->addEntry(ANDROID_CONTROL_AF_MODE,camera_->controls().count(&controls::AfMode)?ANDROID_CONTROL_AF_MODE_AUTO:ANDROID_CONTROL_AF_MODE_OFF);
''' + video_default + r'''
 return result.data[ANDROID_CONTROL_AF_MODE];
}
int main(){
 for(bool lens:{false,true})for(bool pause:{false,true})for(int maximum:{1,2}) {
  Camera camera(lens,pause,maximum);auto modes=available(camera.controls());
  bool caf=lens&&pause&&maximum>=2;
  assert(videoDefault(&camera)==(caf?ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO:lens?ANDROID_CONTROL_AF_MODE_AUTO:ANDROID_CONTROL_AF_MODE_OFF));
  assert((std::find(modes.begin(),modes.end(),ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE)!=modes.end())==caf);
  assert((std::find(modes.begin(),modes.end(),ANDROID_CONTROL_AF_MODE_CONTINUOUS_VIDEO)!=modes.end())==caf);
  for(int mode:{0,1,3,4,99})for(int trigger:{0,1,2}) {
   Settings s;s.data[ANDROID_CONTROL_AF_MODE]={uint8_t(mode)};s.data[ANDROID_CONTROL_AF_TRIGGER]={uint8_t(trigger)};
   ControlList c;int rc=translate(&camera,s,c);
   bool supported=!lens||mode==0||mode==1||((mode==3||mode==4)&&caf);
   assert(rc==(supported?0:-EINVAL));
   if(lens&&supported){assert(c.get(controls::AfMode)==(mode==0?0:mode==1?1:2));if(trigger&&pause)assert(c.get(controls::AfPause)==(trigger==1?(mode==3?0:1):2));}
  }
 }
 Camera rear(true,true),front(false,false);
 for(int mode:{0,1,3,4})for(int state:{0,1,2,3})for(int pause:{0,1,2}) {
  ControlList m;m.set(controls::AfMode,mode==0?0:mode==1?1:2);m.set(controls::AfState,state);m.set(controls::AfPauseState,pause);
  Settings s;s.data[ANDROID_CONTROL_AF_MODE]={uint8_t(mode)};s.data[ANDROID_CONTROL_AF_TRIGGER]={ANDROID_CONTROL_AF_TRIGGER_IDLE};
  auto r=render(&rear,m,s);assert(r.data[ANDROID_CONTROL_AF_MODE]==mode);
  int expected=0;
  if(mode==1)expected=state==1?3:state==2?4:state==3?5:0;
  if((mode==3||mode==4)&&pause!=2)expected=state==1?1:state==2?2:state==3?6:0;
  if((mode==3||mode==4)&&pause==2)expected=state==2?4:5;
  assert(r.data[ANDROID_CONTROL_AF_STATE]==expected);
 }
 for(int key:{ANDROID_CONTROL_AF_MODE,ANDROID_CONTROL_AF_TRIGGER})for(unsigned count:{0u,2u}) {
  Settings s;s.data[key]=std::vector<uint8_t>(count,1);ControlList m;
  assert(translate(&rear,s,m)==-EINVAL);
  auto r=render(&front,m,s);assert(r.data[ANDROID_CONTROL_AF_MODE]==ANDROID_CONTROL_AF_MODE_OFF);
 }
 Settings empty;ControlList m;assert(render(&front,m,empty).data[ANDROID_CONTROL_AF_STATE]==ANDROID_CONTROL_AF_STATE_INACTIVE);
 puts("Production Android CAF: capability gating, mode rejection, start/cancel, passive/locked states, fixed-focus and empty metadata passed");
}
'''
cpp = perf/'check-camera-continuous-af-hal.cpp'
cpp.write_text(code)
subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',
                '-I'+str(base/'lineage/system/media/camera/include'),str(cpp),'-o','/tmp/check-camera-continuous-af-hal'],check=True)
subprocess.run(['/tmp/check-camera-continuous-af-hal'],check=True)
