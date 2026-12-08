from pathlib import Path
import json,subprocess,shutil,zipfile
r=Path('/home/debian/osprey-port/lineage')
p=r/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
s=p.read_text().replace('            byte[] imageBytes = acquireJpegBytesAndClose(capture.image);','            try {\n                mCaptureSession.stopRepeating();\n                mCaptureSession.abortCaptures();\n            } catch (CameraAccessException | IllegalStateException e) {\n                Log.w(TAG, "Could not drain full-resolution preview", e);\n            }\n            byte[] imageBytes = acquireJpegBytesAndClose(capture.image);')
p.write_text(s)
commands=json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
with open('/home/debian/osprey-port/build-camera-preview-java.log','w') as log:
 for i in [17,18,19,20,21,22,25]:
  subprocess.run(commands[i],cwd=r,shell=True,executable='/bin/bash',stdout=log,stderr=subprocess.STDOUT,check=True)
a=r/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2-unsigned.apk'
with zipfile.ZipFile(a,'a',compression=zipfile.ZIP_STORED) as z:
 for lib in ['libjni_jpegutil.so','libjni_tinyplanet.so']:
  z.write(r/'out/target/product/osprey/system/product/lib'/lib,'lib/armeabi-v7a/'+lib)
subprocess.run(commands[26],cwd=r,shell=True,executable='/bin/bash',check=True)
shutil.copy2(a.parent/'Camera2.apk','/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/Camera2-preview-sessions.apk')
