from pathlib import Path
import difflib
import hashlib
import json
import os
import shutil
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
source = base / 'libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'
backup = perf / 'simple-before-shorter-af-settle.cpp'
assert not backup.exists(), 'Preserve the first checkpoint'
before = source.read_text()
old = '''    const uint64_t settleNs = focusSettling_ ||
        std::abs(focusScanPosition_ - previousPosition) >= 64 ? 150000000ULL : 80000000ULL;'''
new = '''    const uint64_t settleNs = focusSettling_ ? 150000000ULL :
        std::abs(focusScanPosition_ - previousPosition) >= 64 ? 100000000ULL : 50000000ULL;'''
assert before.count(old) == 1
backup.write_text(before)
after = before.replace(old, new)
source.write_text(after)
(perf / 'camera-af-shorter-settle.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/src/libcamera/pipeline/simple/simple.cpp',
    tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
env = dict(os.environ)
env['PATH'] = str(base/'lineage/prebuilts/build-tools/linux-x86/bin') + ':' + str(base/'mesa-tools/bin') + ':/usr/bin:/bin'
env['PYTHONPATH'] = str(base/'mesa-tools/lib/python3.13/site-packages')
build = base / 'libcamera-a16-build-arm'
subprocess.run(['ninja', '-C', str(build), '-j4', 'src/android/libcamera-hal.so'], env=env, check=True)
stage = base / 'camera-af-shorter-settle-stage'
subprocess.run(['meson', 'install', '-C', str(build), '--no-rebuild', '--destdir', str(stage)], env=env, check=True)
output = perf / 'libcamera-af-shorter-settle.so'
shutil.copy2(stage / 'vendor/lib/libcamera.so', output)
hashes = {'libcamera_sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'simple_source_sha256': hashlib.sha256(source.read_bytes()).hexdigest()}
(perf / 'camera-af-shorter-settle-hashes.json').write_text(json.dumps(hashes, indent=2))
print(hashes)
