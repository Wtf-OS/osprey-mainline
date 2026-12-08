"""Compare extracted production filter/copy paths; fixtures must match current source."""
from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
port = Path('/home/debian/osprey-port')
source = (port / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp').read_text()
baseline = (perf / 'debayer-before-fused-luma-copy.cpp').read_text()
cpp = perf / 'check-camera-fused-luma-copy.cpp'
fixture = cpp.read_text()
for text, modern in ((baseline, False), (source, True)):
    start = text.index('static void smoothLumaRow(')
    assert text[start:text.index('\n}\n', start) + 2] in fixture, 'Regenerate changed helper fixture'
    marker = '\t\t\tconst Rectangle full(' if modern else '\t\t\t// Filter cached memory;'
    start = text.index(marker)
    end = text.index('\n\t\t}\n\t}\n\tfor (unsigned int i = 0;', start)
    assert text[start:end] in fixture, 'Regenerate changed production path fixture'
subprocess.run(['c++', '-std=c++20', '-O2', '-Wall', '-Wextra', '-Werror',
                '-fsanitize=address,undefined', str(cpp), '-lyuv',
                '-o', '/tmp/check-camera-fused-luma-copy'], check=True)
subprocess.run(['/tmp/check-camera-fused-luma-copy'], check=True)
compiler = port / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi24-clang++'
subprocess.run([str(compiler), '-std=c++20', '-O2', '-mfpu=neon', '-Wall', '-Wextra', '-Werror',
                '-I' + str(port / 'lineage/external/libyuv/include'), str(cpp),
                '-L' + str(port / 'lineage/out/target/product/osprey/system/vendor/lib'),
                '-lyuv', '-static-libstdc++', '-o', str(cpp.with_suffix(''))], check=True)
