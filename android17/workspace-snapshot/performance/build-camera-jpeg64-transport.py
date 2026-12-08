"""Build isolated JPEG64 transport using the exact current production encoder."""
from pathlib import Path
import ast
import hashlib
import json
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = base / 'libcamera-osprey'
build = base / 'libcamera-a16-build-arm'
llvm = base / 'android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin'
dependencies = base / 'camera-jpeg64-bench'
tree = ast.parse((perf / 'check-camera-jpeg-bounds.py').read_text())
header = next(ast.literal_eval(node.value) for node in tree.body
              if isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
              and target.id == 'header' for target in node.targets))
encoder = (source / 'src/android/jpeg/encoder_libjpeg.cpp').read_text()
manager = encoder[encoder.index('class JpegDestination'):encoder.index('constexpr uint8_t expandJpegLuma')]
helpers = encoder[encoder.index('constexpr uint8_t expandJpegLuma'):encoder.index('struct JPEGPixelFormatInfo')]
methods = encoder[encoder.index('void EncoderLibJpeg::compressRGB('):]

# Standalone codec checks exercise the fallback algorithm; IPC has its own device checks.
if 'jpegabi::encode' in methods:
    dispatch = methods.index('    if (raw420_ && size_t(compress_.image_width)')
    fallback = methods.index('    return encode(frame.planes(), target, exifData, quality);', dispatch)
    methods = methods[:dispatch] + methods[fallback:]
    assert 'jpegabi::encode' not in methods

(perf / 'jpeg64-engine-generated.h').write_text(
    '// Generated from the current production encoder; do not edit.\n#pragma once\n'
    '#include <arm_neon.h>\n' + header + manager + helpers + methods)
common = ['-std=c++20', '-O3', '-D_FILE_OFFSET_BITS=64', '-DLIBCAMERA_BASE_PRIVATE',
          '-I' + str(source / 'include'), '-I' + str(base / 'lineage/external/libjpeg-turbo'),
          '-I' + str(base / 'lineage/external/libyuv/include'), '-pthread']
commands = [
    [str(llvm / 'aarch64-linux-android35-clang++'), *common,
     str(perf / 'jpeg64-worker.cpp'), str(dependencies / 'libjpeg.a'),
     str(dependencies / 'yuv/libyuv.a'), '-static', '-o', str(perf / 'jpeg64-worker')],
    [str(llvm / 'armv7a-linux-androideabi35-clang++'), *common,
     '-Wall', '-Wextra', '-Werror', '-include', str(build / 'config.h'),
     '-I' + str(build / 'include'), str(source / 'src/libcamera/process.cpp'),
     str(perf / 'check-camera-jpeg64-transport.cpp'),
     str(build / 'src/libcamera/base/libcamera-base.so'), '-static-libstdc++',
     '-o', str(perf / 'check-camera-jpeg64-transport')],
]
for command in commands:
    subprocess.run(command, check=True)
(perf / 'camera-jpeg64-transport-build.json').write_text(json.dumps({
    'encoder_source_sha256': hashlib.sha256(encoder.encode()).hexdigest(),
    'commands': commands,
}, indent=2))
