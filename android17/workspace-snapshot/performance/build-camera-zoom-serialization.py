from pathlib import Path
import json,subprocess,zipfile,shutil,shlex,re
root=Path('/home/debian/osprey-port/lineage')
perf=Path(__file__).resolve().parent
commands=json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
# Cached Ninja commands skip javac when its transient response file is missing.
app=root/'packages/apps/Camera2'
patterns=re.findall(r'"([^"]+)"',re.search(r'\bsrcs:\s*\[(.*?)\]',(app/'Android.bp').read_text(),re.S)[1])
expected={str(file.relative_to(root)) for pattern in patterns for file in app.glob(pattern)}
rsp=root/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/javac/Camera2.jar.rsp'
assert rsp.is_file() and expected and set(shlex.split(rsp.read_text()))==expected, 'Restore the complete Camera2 javac source response file before using cached commands'
portability=root/'out/soong/.intermediates/frameworks/ex/camera2/portability/android-ex-camera2-portability/android_common/javac/android-ex-camera2-portability.jar'
assert portability.stat().st_mtime>=max(file.stat().st_mtime for file in (root/'frameworks/ex/camera2/portability/src').rglob('*.java')), 'Rebuild portability after changing its source'
with zipfile.ZipFile(portability) as jar:
 assert 'com/android/ex/camera2/portability/AndroidCameraAgentImpl$AndroidCameraProxyImpl.class' in jar.namelist(), 'Rebuild the actual portability classes first'
with (perf/'build-camera-zoom-serialization.log').open('w') as log:
 for i in [17,18,19,20,21,22,25]:
  subprocess.run(commands[i],cwd=root,shell=True,executable='/bin/bash',stdout=log,stderr=subprocess.STDOUT,check=True)
with zipfile.ZipFile(root/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/withres/Camera2.jar') as jar:
 for name in ['com/android/camera/CameraActivity.class','com/android/camera/VideoModule.class','com/android/ex/camera2/portability/AndroidCameraAgentImpl$AndroidCameraProxyImpl.class']:
  assert name in jar.namelist(), name
apk=root/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2-unsigned.apk'
with zipfile.ZipFile(apk,'a',compression=zipfile.ZIP_STORED) as z:
 for lib in ['libjni_jpegutil.so','libjni_tinyplanet.so']:
  z.write(root/'out/soong/.intermediates/packages/apps/Camera2/jni'/lib.removesuffix('.so')/'android_product_arm_armv8-a_cortex-a53_shared'/lib,'lib/armeabi-v7a/'+lib)
subprocess.run(commands[26],cwd=root,shell=True,executable='/bin/bash',check=True)
for dest in [perf/'Camera2-preview-sessions.apk',root/'out/target/product/osprey/system/product/app/Camera2/Camera2.apk']:
 shutil.copy2(apk.parent/'Camera2.apk',dest)
print('Camera2 built, signed and synchronized with product APK.')
