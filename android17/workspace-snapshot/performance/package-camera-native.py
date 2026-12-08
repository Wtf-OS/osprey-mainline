from pathlib import Path
import json,subprocess,zipfile,shutil
r=Path('/home/debian/osprey-port/lineage')
p=r/'packages/apps/Camera2/Android.bp'
s=p.read_text()
assert 'use_embedded_native_libs:' not in s
s=s.replace('    jni_libs: [','    use_embedded_native_libs: true,\n    jni_libs: [')
p.write_text(s)
a=r/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2-unsigned.apk'
with zipfile.ZipFile(a,'a',compression=zipfile.ZIP_STORED) as z:
 for lib in ['libjni_jpegutil.so','libjni_tinyplanet.so']:
  z.write(r/'out/target/product/osprey/system/product/lib'/lib,'lib/armeabi-v7a/'+lib)
commands=json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
subprocess.run(commands[26],cwd=r,shell=True,executable='/bin/bash',check=True)
shutil.copy2(a.parent/'Camera2.apk','/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/Camera2-preview-sessions.apk')
