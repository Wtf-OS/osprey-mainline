from pathlib import Path
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
root = base / 'libcamera-osprey/src/android/jpeg'
s = (root / 'post_processor_jpeg.cpp').read_text()
a = s.index('\tuint8_t flashState = ')
b = s.index('\n\texif.setWhiteBalance', a)
block = s[a:b]
h = (root / 'exif.h').read_text()
a = h.index('\tenum Flash {')
enum = h[a:h.index('\n\t};', a) + 4]
code = '''#include <cassert>
#include <cstdint>
#include <map>
#include <cstdio>
#include <system/camera_metadata_tags.h>
struct camera_metadata_ro_entry_t { struct {const uint8_t *u8;} data; };
struct Metadata {
 std::map<int,uint8_t> values;
 bool getEntry(int key, camera_metadata_ro_entry_t *entry) const {
  auto it=values.find(key);if(it==values.end())return false;
  entry->data.u8=&it->second;return true;
 }
};
struct Exif {
''' + enum + '''
 int value=-1;
 void setFlash(Flash flash){value=flash;}
};
int tag(int state,int ae,int mode) {
 Metadata result{{{ANDROID_FLASH_STATE,uint8_t(state)},{ANDROID_FLASH_MODE,uint8_t(mode)}}};
 Metadata requestMetadata{{{ANDROID_CONTROL_AE_MODE,uint8_t(ae)}}};
 const Metadata *resultMetadata=&result;
 camera_metadata_ro_entry_t entry{};
 Exif exif;
''' + block + '''
 return exif.value;
}
int main(){
 assert(tag(ANDROID_FLASH_STATE_UNAVAILABLE,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_OFF)==0x20);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_OFF)==0x10);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x09);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x08);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x19);
 assert(tag(ANDROID_FLASH_STATE_READY,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH,ANDROID_FLASH_MODE_OFF)==0x18);
 assert(tag(ANDROID_FLASH_STATE_FIRED,ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE,ANDROID_FLASH_MODE_SINGLE)==0x59);
 assert(tag(ANDROID_FLASH_STATE_PARTIAL,ANDROID_CONTROL_AE_MODE_ON,ANDROID_FLASH_MODE_TORCH)==0x09);
 assert(tag(ANDROID_FLASH_STATE_UNAVAILABLE,ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH,ANDROID_FLASH_MODE_SINGLE)==0x20);
 puts("EXIF production flash mapping: nine actual-state/mode cases passed");
}
'''
p = perf / 'check-camera-exif-flash.cpp'
p.write_text(code)
subprocess.run(['/usr/bin/c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined','-I'+str(base/'lineage/system/media/camera/include'),str(p),'-o','/tmp/check-camera-exif-flash'],check=True)
subprocess.run(['/tmp/check-camera-exif-flash'],check=True)
