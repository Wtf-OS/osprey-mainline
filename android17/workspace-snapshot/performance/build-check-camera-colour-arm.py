from pathlib import Path
import subprocess
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');compiler=base/'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler),'-std=c++20','-O2','-mfpu=neon','-Wall','-Wextra','-Werror','-static-libstdc++','-I'+str(base/'lineage/external/libyuv/include'),str(perf/'check-camera-colour-fused.cpp'),str(perf/'libyuv-phone.so'),'-o',str(perf/'check-camera-colour-fused')],check=True)

