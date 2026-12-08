"""Compare exact old/new ISP filter bodies, including stride padding."""
from pathlib import Path
import subprocess
import tempfile

root=Path(__file__).resolve().parent
new=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
if 'bool lumaCopied = false;' in new:
    subprocess.run(['python3', str(root/'check-camera-fused-luma-copy.py')], check=True)
    raise SystemExit(0)
old=(root/'debayer-before-inplace-luma.cpp').read_text()
allocation_begin=new.index('\t\tconst size_t chromaWidth =')
allocation_end=new.index('\n\t} else {', allocation_begin)
allocation=new[allocation_begin:allocation_end]
def filter_body(text):
    begin=text.index('\t\t\t// Filter cached memory;')
    end=text.index('\t\t\tif (metadata.status != FrameMetadata::FrameError) {', begin)
    return text[begin:end]
header=r'''
#include <algorithm>
#include <cassert>
#include <cstdint>
#include <cstdlib>
#include <cerrno>
#include <vector>
#include <cstring>
#include <libyuv.h>
namespace controls::draft { enum { NoiseReductionModeOff=0, NoiseReductionModeFast=1, NoiseReductionModeHighQuality=2 }; }
struct FrameMetadata { enum { FrameError=1 }; int status=0; };
struct Size { unsigned width,height; };
std::vector<uint8_t> run(bool old, unsigned width, unsigned height, bool chroma, bool luma, int mode) {
    const unsigned nv12Stride_=(width+127)&~127U;
    const size_t ySize=nv12Stride_*height, uvSize=nv12Stride_*((height+1)/2);
    Size window_{width,height};
    struct { unsigned stride; } outputConfig_{width*4};
    std::vector<uint8_t> rgbBuffer_(width*4*height), nv12Buffer_(ySize+uvSize);
    std::vector<uint8_t> chromaBuffer_(old ? nv12Stride_*height : 0);
    uint32_t random=123;
    for(auto &v:rgbBuffer_) {random=random*1664525+1013904223;v=random>>24;}
    bool chromaDenoise_=chroma, lumaDenoise_=luma, colourBoost_=false;
    int noiseMode=mode;
    FrameMetadata metadata;
'''
helper_begin=new.index('static void smoothLumaRow(')
helper_end=new.index('\n}\n',helper_begin)+2
helper=new[helper_begin:helper_end]
colour_begin=new.index('static int colourToNv12(')
colour_end=new.index('\n}\n',colour_begin)+2
helper=new[colour_begin:colour_end]+'\n'+helper
header=header.replace('namespace controls::draft',helper+'\nnamespace controls::draft',1)
header += 'struct { Size size; } outputCfg{window_};\nif(!old) {\n'+allocation+'\n}\n'
code=header+'if(old) {\n'+filter_body(old)+'\n} else {\n'+filter_body(new)+r'''
}
assert(metadata.status!=FrameMetadata::FrameError);
return nv12Buffer_;
}
int main() {
    for(auto size:std::vector<Size>{{2,2},{6,5},{18,10},{1272,720},{2552,1920},{4152,3120}})
      for(bool chroma:{false,true}) for(bool luma:{false,true}) for(int mode:{0,1,2})
        assert(run(true,size.width,size.height,chroma,luma,mode)==run(false,size.width,size.height,chroma,luma,mode));
}
'''
with tempfile.TemporaryDirectory() as temp:
    cpp=Path(temp)/'check.cpp'; binary=Path(temp)/'check';cpp.write_text(code)
    subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror',
                    '-fsanitize=address,undefined',str(cpp),'-lyuv','-o',str(binary)],check=True)
    subprocess.run([str(binary)],check=True)
print('72 old/new filter cases: exact Y/UV equality including padding; ASan/UBSan passed.')
