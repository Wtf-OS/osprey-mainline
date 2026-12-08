from pathlib import Path
import difflib
import hashlib
import json
import os
import shutil
import subprocess

base = Path('/home/debian/osprey-port')
root = base / 'libcamera-osprey'
perf = Path(__file__).resolve().parent
path = root / 'src/libcamera/software_isp/debayer_cpu.cpp'
before = path.read_text()
assert hashlib.sha256(path.read_bytes()).hexdigest() == '149ae55e87764fa5baeb3125cb4f19a6f91dada3427c2dd797e29438e3028bcf'
backup = perf / 'debayer-before-luma-row-stream.cpp'
assert not backup.exists(), 'Preserve the first source checkpoint'
backup.write_text(before)
helper = (perf / 'luma-row-stream-candidate.h').read_text()
helper = helper[helper.index('static size_t smoothLumaScratchBytes'):].replace('assert(width && height);', 'ASSERT(width && height);')
after = before
assert '#include <libyuv/scale.h>' in after
after = after.replace('#include <libyuv/scale.h>', '#include <libyuv/scale.h>\n#include <libyuv/cpu_id.h>\n#include <libyuv/scale_row.h>')
start = after.index('static void smoothLumaRow(')
end = after.index('\n}\n', start) + 3
after = after[:end] + '\n' + helper + after[end:]
needle = '\t\tconst size_t lumaSize = size_t(nv12Stride_) * outputCfg.size.height;\n'
assert after.count(needle) == 1
after = after.replace(needle, '')
needle = 'lumaSize + smallLuma'
assert after.count(needle) == 1
after = after.replace(needle, 'smallLuma + smoothLumaScratchBytes(outputCfg.size.width, outputCfg.size.height, nv12Stride_)')
start = after.index('\t\t\t\tif (lumaBuffer_.size() >= smallSize + ySize) {')
end = after.index('\n\t\t\t}\n\t\t\tif (metadata.status', start)
after = after[:start] + '''\t\t\t\tif (lumaBuffer_.size() >= smallSize + smoothLumaScratchBytes(width, height, nv12Stride_)) {
\t\t\t\t\tuint8_t *original = y;
\t\t\t\t\tuint8_t *small = lumaBuffer_.data(), *smooth = small + smallSize;
\t\t\t\t\tret = libyuv::ScalePlane(original, nv12Stride_, width, height,
\t\t\t\t\t\t\t\t small, halfWidth, halfWidth, halfHeight, libyuv::kFilterBox);
\t\t\t\t\tconst bool copyLuma = crop == full && !(width & 1) && !(height & 1);
\t\t\t\t\tuint8_t *target = copyLuma ? planes[0].data() : original;
\t\t\t\t\tif (!ret)
\t\t\t\t\t\tret = smoothLumaPlane(target, original, small, smooth, width, height, nv12Stride_);
\t\t\t\t\tif (ret)
\t\t\t\t\t\tmetadata.status = FrameMetadata::FrameError;
\t\t\t\t\telse
\t\t\t\t\t\tlumaCopied = copyLuma;
\t\t\t\t}''' + after[end:]
path.write_text(after)
(perf / 'camera-luma-row-stream.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',
    tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
env = os.environ.copy()
env['PATH'] = str(base/'lineage/prebuilts/build-tools/linux-x86/bin') + ':' + str(base/'mesa-tools/bin') + ':/usr/bin:/bin'
env['PYTHONPATH'] = str(base/'mesa-tools/lib/python3.13/site-packages')
build = base / 'libcamera-a16-build-arm'
subprocess.run(['ninja', '-C', str(build), '-j4', 'src/android/libcamera-hal.so'], env=env, check=True)
stage = base / 'camera-luma-row-stream-stage'
subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild', '--destdir', str(stage)], env=env, check=True)
output = perf / 'libcamera-luma-row-stream.so'
shutil.copy2(stage / 'vendor/lib/libcamera.so', output)
result = {'libcamera_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'debayer_source_sha256': hashlib.sha256(path.read_bytes()).hexdigest()}
(perf / 'camera-luma-row-stream-hashes.json').write_text(json.dumps(result, indent=2) + '\n')
print(result)
