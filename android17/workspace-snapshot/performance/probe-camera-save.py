from pathlib import Path
import json,subprocess
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
s=p.read_text().replace('if (request.getTag() == RequestTag.CAPTURE) {\n                        // Add','if (request.getTag() == RequestTag.CAPTURE) {\n                        Log.d(TAG, "Still metadata received");\n                        // Add').replace('Image image = reader.acquireLatestImage();','Image image = reader.acquireLatestImage();\n                        Log.d(TAG, "Still image received: " + (image != null));')
p.write_text(s)
r=Path('/home/debian/osprey-port/lineage')
commands=json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
with open('/home/debian/osprey-port/build-camera-preview-java.log','w') as log:
 for i in [17,18,19,20,21,22,25,26]:
  subprocess.run(commands[i],cwd=r,shell=True,executable='/bin/bash',stdout=log,stderr=subprocess.STDOUT,check=True)
import shutil
shutil.copy2(r/'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2.apk','/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/Camera2-preview-sessions.apk')
