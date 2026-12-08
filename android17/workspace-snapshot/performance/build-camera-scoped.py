"""Rebuild Camera2 from cached Android commands, including Ninja's transient source list."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess
import zipfile

port = Path('/home/debian/osprey-port')
root = port / 'lineage'
perf = Path(__file__).resolve().parent
camera = root / 'packages/apps/Camera2'
patterns = ('src/**/*.java', 'src_pd/**/*.java', 'src_pd_gcam/**/*.java')
blueprint = (camera / 'Android.bp').read_text()
source_block = blueprint.split('    srcs: [', 1)[1].split(']', 1)[0]
assert re.findall(r'"([^"]+)"', source_block) == list(patterns), 'Review changed source groups'
sources = sorted(path.relative_to(root).as_posix()
                 for pattern in patterns for path in camera.glob(pattern))
assert len(sources) > 500 and len(sources) == len(set(sources))
assert 'packages/apps/Camera2/src/com/android/camera/app/CameraApp.java' in sources
assert 'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java' in sources
intermediates = root / 'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common'
response = intermediates / 'javac/Camera2.jar.rsp'
response.parent.mkdir(parents=True, exist_ok=True)
response.write_text('\n'.join(sources) + '\n')
commands = json.loads((port / 'camera-preview-commands.json').read_text())
assert len(commands) == 27 and 'Camera2.jar.rsp' in commands[17]
jni = {}
for name in ('libjni_jpegutil', 'libjni_tinyplanet'):
    library = (root / 'out/soong/.intermediates/packages/apps/Camera2/jni' / name /
               'android_product_arm_armv8-a_cortex-a53_shared' / (name + '.so'))
    data = library.read_bytes()
    assert data[:5] == b'\x7fELF\x01' and data[18:20] == b'\x28\x00', 'Expected ARM32 JNI'
    jni['lib/armeabi-v7a/' + library.name] = data
env = dict(os.environ, PATH=str(root / 'prebuilts/jdk/jdk21/linux-x86/bin') + ':/usr/bin:/bin')
with (perf / 'build-camera-scoped.log').open('w') as log:
    for index in (17, 18, 19, 20, 21, 22, 25, 26):
        if index == 26:
            unsigned = intermediates / 'Camera2-unsigned.apk'
            with zipfile.ZipFile(unsigned, 'a') as archive:
                for name, data in jni.items():
                    assert name not in archive.namelist(), 'JNI already packed; review cached commands'
                    archive.writestr(name, data, compress_type=zipfile.ZIP_STORED)
            aligned = intermediates / 'Camera2-jni-aligned.apk'
            subprocess.run([str(root / 'out/host/linux-x86/bin/zipalign'), '-f', '-P', '16',
                            '4', str(unsigned), str(aligned)], check=True)
            aligned.replace(unsigned)
        print('Camera2 command', index, flush=True)
        subprocess.run(commands[index], cwd=root, shell=True, executable='/bin/bash',
                       env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
        if index == 17:
            with zipfile.ZipFile(intermediates / 'javac/Camera2.jar') as jar:
                assert 'com/android/camera/app/CameraApp.class' in jar.namelist()
                assert 'com/android/camera/one/v2/OneCameraImpl.class' in jar.namelist()
apk = intermediates / 'Camera2.apk'
with zipfile.ZipFile(apk) as archive:
    dex = archive.read('classes.dex')
    assert len(dex) > 1_000_000, 'Incomplete Camera2 DEX'
    assert b'Lcom/android/camera/app/CameraApp;' in dex
    assert b'Lcom/android/camera/one/v2/OneCameraImpl;' in dex
    for name, data in jni.items():
        assert archive.read(name) == data and archive.getinfo(name).compress_type == zipfile.ZIP_STORED
subprocess.run([str(root / 'out/host/linux-x86/bin/zipalign'), '-c', '-P', '16',
                '4', str(apk)], check=True)
destination = perf / 'Camera2-scoped.apk'
shutil.copy2(apk, destination)
print('Complete Camera2 APK:', hashlib.sha256(destination.read_bytes()).hexdigest())
