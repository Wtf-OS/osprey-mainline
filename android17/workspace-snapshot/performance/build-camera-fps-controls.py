from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');src=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=src/'src/android/camera_device.cpp';s=p.read_text();(perf/'camera-device-before-fps-controls.cpp').write_text(s)
block='''    if (camera_->controls().count(&controls::FrameDurationLimits) &&
        settings.getEntry(ANDROID_CONTROL_AE_TARGET_FPS_RANGE, &entry)) {
        if (entry.count != 2 || entry.data.i32[0] <= 0 ||
            entry.data.i32[1] < entry.data.i32[0] || entry.data.i32[1] > 1000000)
            return -EINVAL;
        const std::array<int64_t, 2> durations = {
            1000000LL / entry.data.i32[1], 1000000LL / entry.data.i32[0]
        };
        controls.set(controls::FrameDurationLimits, std::span<const int64_t, 2>(durations));
    }
'''
a='    if (camera_->controls().count(&controls::draft::OspreyFlashMode)) {';assert s.count(a)==1;s=s.replace(a,block+a)
p.write_text(s)
code=r'''
#include <array>
#include <span>
#include <cstdint>
#include <cerrno>
#include <cassert>
#include <climits>
namespace controls { static const int FrameDurationLimits=1; }
const int ANDROID_CONTROL_AE_TARGET_FPS_RANGE=2;
struct Entry { unsigned count; struct {const int32_t *i32;} data; };
struct Settings { bool present; Entry entry; bool getEntry(int,Entry *e){*e=entry;return present;} };
struct Map {bool supported; unsigned count(const int*){return supported;} };
struct Camera {Map map;Map &controls(){return map;}};
struct Output { unsigned writes=0;std::array<int64_t,2> values{};void set(int,std::span<const int64_t,2> d){writes++;values={d[0],d[1]};}};
int translate(Camera *camera_,Settings settings,Output &controls){Entry entry;
'''+block+r'''
return 0;}
int main(){
 for(auto pair:std::array<std::array<int32_t,2>,5>{{{15,30},{30,30},{1,1},{1,1000000},{60,120}}}) {
  Camera camera{{true}};Output output;assert(translate(&camera,{true,{2,{pair.data()}}},output)==0);
  assert(output.writes==1 && output.values[0]==1000000LL/pair[1] && output.values[1]==1000000LL/pair[0] && output.values[0]<=output.values[1]);
 }
 for(auto pair:std::array<std::array<int32_t,2>,5>{{{0,30},{-1,30},{30,15},{1,1000001},{1,INT_MAX}}}){
  Camera camera{{true}};Output output;assert(translate(&camera,{true,{2,{pair.data()}}},output)==-EINVAL && !output.writes);
 }
 int32_t fps[2]={30,30};for(unsigned count:{0,1,3}){Camera camera{{true}};Output output;assert(translate(&camera,{true,{count,{nullptr}}},output)==-EINVAL && !output.writes);}
 Camera unsupported{{false}};Output output;assert(translate(&unsupported,{true,{0,{nullptr}}},output)==0 && !output.writes);
 Camera camera{{true}};assert(translate(&camera,{false,{0,{nullptr}}},output)==0 && !output.writes);
}
'''
(perf/'check-camera-fps-controls.cpp').write_text(code)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(perf/'check-camera-fps-controls.cpp'),'-o','/tmp/check-camera-fps-controls'],check=True)
subprocess.run(['/tmp/check-camera-fps-controls'],check=True)
print('Actual FPS translation: fixed/variable ranges, malformed count/values and unsupported controls passed')
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
