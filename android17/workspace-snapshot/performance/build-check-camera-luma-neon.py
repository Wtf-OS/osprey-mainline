from pathlib import Path
import subprocess
root=Path(__file__).resolve().parent
source=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
begin=source.index('static void smoothLumaRow(');end=source.index('\n}\n',begin)+2
helper=source[begin:end]
p=root/'check-camera-luma-neon.cpp';code=p.read_text();begin=code.index('static void smoothLumaRow(');end=code.index('\n}\n',begin)+2
code = code[:begin]+helper+code[end:]
code = code.replace('smoothLumaRow(orig,smooth,width);', 'smoothLumaRow(orig,orig,smooth,width);')
code = code.replace('smoothLumaRow(a1.data()+row*4152,filtered.data()+row*4152,4152);',
                    'smoothLumaRow(a1.data()+row*4152,a1.data()+row*4152,filtered.data()+row*4152,4152);')
assert 'smoothLumaRow(orig,orig,smooth,width);' in code
p.write_text(code)
compiler='/home/debian/osprey-port/android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([compiler,'-std=c++20','-O2','-mfpu=neon','-fno-vectorize','-fno-slp-vectorize','-Wall','-Wextra','-Werror','-static-libstdc++',str(p),'-o',str(root/'check-camera-luma-neon')],check=True)
