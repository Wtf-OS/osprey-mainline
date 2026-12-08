"""Build tests against the actual libcamera Process; no HAL or device install."""
from pathlib import Path
import json
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = base / 'libcamera-osprey'
build = base / 'libcamera-a16-build-arm'
toolchain = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin'
commands = []
for files, target in (
    ([source / 'test/libtest/test.cpp', source / 'test/process/process_test.cpp'], 'camera-process-test-arm32'),
    ([perf / 'check-camera-raw-transport.cpp'], 'camera-raw-transport-test-arm32'),
    ([perf / 'raw-abi-real-parent.cpp'], 'raw-abi-real-parent-arm32'),
):
    command = [str(toolchain / 'armv7a-linux-androideabi35-clang++'), '-std=c++20', '-O3', '-g',
               '-D_FILE_OFFSET_BITS=64', '-DLIBCAMERA_BASE_PRIVATE', '-Wall', '-Wextra', '-Werror',
               '-Wno-unused-function', '-static-libstdc++', '-pthread', '-include', str(build / 'config.h'),
               '-I' + str(source / 'include'), '-I' + str(build / 'include'),
               '-I' + str(source / 'test/libtest'), str(source / 'src/libcamera/process.cpp'),
               *map(str, files), str(build / 'src/libcamera/base/libcamera-base.so'), '-o', str(perf / target)]
    subprocess.run(command, check=True)
    commands.append(command)
(perf / 'camera-raw-transport-build.json').write_text(json.dumps(commands, indent=2))
