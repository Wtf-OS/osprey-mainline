"""Check the archived rejected four-buffer candidate; do not apply it to runtime."""
from pathlib import Path
import re
import subprocess
import tempfile

perf = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as directory:
    temp = Path(directory)
    file = temp/'src/libcamera/pipeline/simple/simple.cpp'
    file.parent.mkdir(parents=True)
    file.write_bytes((perf/'queue-buffers-before-simple.cpp').read_bytes())
    subprocess.run(['patch','--batch','-p1','-d',str(temp)],
                   input=(perf/'camera-small-stream-buffers-rejected.patch').read_bytes(),check=True)
    source = file.read_text()
a = source.index('\t\tconst unsigned int bufferCount = cfg.bufferCount;')
b = source.index('\t\tif (cfg.bufferCount != bufferCount)', a)
constants = '\n'.join(re.findall(r'\bstatic constexpr unsigned int kNumBuffers\w+ = \d+;', source))
code = r'''
#include <algorithm>
#include <cassert>
#include <cstdio>
namespace formats { enum { NV12, RAW }; }
struct Config { unsigned bufferCount; struct { unsigned width,height; } size; int pixelFormat; };
struct Data { bool swIsp_; };
''' + constants + r'''
unsigned count(unsigned requested, unsigned width, unsigned height, int format, bool isp) {
 Config cfg{requested,{width,height},format};Data data{isp};Data*data_=&data;
''' + source[a:b] + r'''
 return cfg.bufferCount;
}
int main() {
 assert(count(0,1280,720,formats::NV12,true)==4);
 assert(count(0,1272,720,formats::NV12,true)==4);
 assert(count(0,1280,720,formats::NV12,false)==2);
 assert(count(0,1280,720,formats::RAW,true)==2);
 assert(count(0,4152,3120,formats::NV12,true)==2);
 assert(count(0,2552,1920,formats::NV12,true)==2);
 for(unsigned n:{1u,2u,3u,4u,16u,32u})assert(count(n,1280,720,formats::NV12,true)==n);
 assert(count(33,1280,720,formats::NV12,true)==32);
 assert(count(32,4152,3120,formats::NV12,true)==2);
 assert(count(32,4152,3120,formats::NV12,false)==32);
 assert(count(0,2000,1000,formats::NV12,true)==4);
 assert(count(0,2001,1000,formats::NV12,true)==2);
 puts("Production buffer policy: small NV12, explicit counts, format/ISP gates and large-frame cap passed");
}
'''
cpp = perf/'check-camera-small-stream-buffers.cpp'
cpp.write_text(code)
subprocess.run(['c++','-std=c++20','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(cpp),'-o','/tmp/check-camera-small-stream-buffers'],check=True)
subprocess.run(['/tmp/check-camera-small-stream-buffers'],check=True)
