from pathlib import Path
import subprocess
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text().replace('kNumBuffersDefault = 4;', 'kNumBuffersDefault = 2;').replace('kNumInternalBuffers = 4;', 'kNumInternalBuffers = 2;')
p.write_text(s)
subprocess.run(['/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin/ninja','-C','/home/debian/osprey-port/libcamera-a16-build-arm','-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run(['/home/debian/osprey-port/mesa-tools/bin/meson','install','-C','/home/debian/osprey-port/libcamera-a16-build-arm','--no-rebuild','--destdir','/home/debian/osprey-port/libcamera-a16-stage'],check=True,stdout=subprocess.DEVNULL)
exec(Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/stage-camera-runtime.py').read_text())
