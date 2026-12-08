from pathlib import Path
import json
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = (base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
start = source.index('static void smoothLumaRow(')
end = source.index('\n}\n', start) + 3
(perf / 'luma-row-production-generated.h').write_text(source[start:end])
command = [str(base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi35-clang++'),
           '-std=c++20', '-O3', '-mfpu=neon', '-UNDEBUG', '-Wall', '-Wextra', '-Werror', '-static-libstdc++',
           '-I' + str(base / 'lineage/external/libyuv/include'), str(perf / 'check-camera-luma-row-stream.cpp'),
           str(base / 'lineage/out/target/product/osprey/system/vendor/lib/libyuv.so'),
           '-o', str(perf / 'check-camera-luma-row-stream')]
subprocess.run(command, check=True)
(perf / 'camera-luma-row-stream-build.json').write_text(json.dumps(command, indent=2) + '\n')
