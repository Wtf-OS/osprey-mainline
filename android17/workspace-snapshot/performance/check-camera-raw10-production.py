from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');source=(base/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text();p=perf/'check-camera-raw10-neon.cpp';code=p.read_text()
def extract(text,function):
 a=text.index(function);a=text.rfind('template<',0,a);opening=text.index('{',a);depth=1;b=opening+1
 while depth:depth+=(text[b]=='{')-(text[b]=='}');b+=1
 return a,b,text[a:b]
a,b,body=extract(source,'int DebayerCpu::debayer10PNeon');aa,bb,_=extract(code,'int New::raw10Neon');code=code[:aa]+body.replace('DebayerCpu::debayer10PNeon','New::raw10Neon')+code[bb:]
for name in ['BGBG','GRGR','GBGB','RGRG']:
 a,b,body=extract(source,'void DebayerCpu::debayer10P_'+name);aa,bb,_=extract(code,'void New::debayer10P_'+name);body=body.replace('DebayerCpu::','New::').replace('debayer10PNeon<','raw10Neon<');code=code[:aa]+body+code[bb:]
p.write_text(code)
compiler=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++';subprocess.run([str(compiler),'-std=c++20','-O3','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++',str(p),'-o',str(perf/'check-camera-raw10-neon')],check=True)
