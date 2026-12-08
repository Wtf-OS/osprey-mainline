from pathlib import Path
import subprocess
s=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp').read_text()
a=s.index('            const int sx =')
b=s.index('            focusSmoothGradient +=',a)
block=s[a:b]
code='#include <vector>\n#include <cassert>\n#include <random>\n#include <cstdio>\nint main() {\n std::mt19937 rng(51);\n unsigned cases=0;\n for (unsigned w: {8U,17U,1280U}) for (unsigned h: {8U,19U,720U}) {\n  struct {unsigned stride;} cfg{w+7};\n  std::vector<unsigned char> y(cfg.stride*h);\n  for (auto &v:y) v=rng();\n  for (unsigned row=2;row<h-2;row+=3) for (unsigned col=2;col<w-2;col+=3) {\n   unsigned i=row*cfg.stride+col;\n' + block + '\n   int rx=0,ry=0;\n   for (int a=0;a<2;a++) for (int b=0;b<2;b++) {\n    rx += int(y[i+a*cfg.stride+1+b])-y[i+a*cfg.stride-2+b];\n    ry += int(y[i+(1+a)*cfg.stride+b])-y[i+(-2+a)*cfg.stride+b];\n   }\n   assert(sx==rx && sy==ry);\n   assert(sx*sx+sy*sy>=0);\n   ++cases;\n  }\n }\n printf("%u bounded production diagnostic stencil cases passed\\n", cases);\n}\n'
p=Path('/tmp/check-camera-af-noise.cpp');p.write_text(code)
subprocess.run(['c++','-std=c++17','-O1','-fsanitize=address,undefined','-g',str(p),'-o','/tmp/check-camera-af-noise'],check=True)
subprocess.run(['/tmp/check-camera-af-noise'],check=True)
