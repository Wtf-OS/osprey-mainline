from pathlib import Path
import json,subprocess,zipfile,shutil
r=Path('/home/debian/osprey-port/lineage')
p=r/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
s=p.read_text().replace('size.getWidth() == 1280 && size.getHeight() == 960','size.getWidth() == 1272 && size.getHeight() == 720').replace('new Size(1280, 960)','new Size(1272, 720)')
p.write_text(s)
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text()
a='\tif (data->useConversion_) {\n\t\tif (data->converter_)\n\t\t\tdata->converter_->stop();'
b='\t// Stop raw capture before draining ISP workers and returning request buffers.\n\tvideo->bufferReady.disconnect(data, &SimpleCameraData::imageBufferReady);\n\tvideo->streamOff();\n\n'+a
assert s.count(a)==1
s=s.replace(a,b).replace('\n\tvideo->streamOff();\n\tvideo->releaseBuffers();','\n\tvideo->releaseBuffers();').replace('\n\tvideo->bufferReady.disconnect(data, &SimpleCameraData::imageBufferReady);\n\n\tdata->clearIncompleteRequests();','\n\tdata->clearIncompleteRequests();')
p.write_text(s)
subprocess.run(['/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin/ninja','-C','/home/debian/osprey-port/libcamera-a16-build-arm','-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run(['/home/debian/osprey-port/mesa-tools/bin/meson','install','-C','/home/debian/osprey-port/libcamera-a16-build-arm','--no-rebuild','--destdir','/home/debian/osprey-port/libcamera-a16-stage'],check=True,stdout=subprocess.DEVNULL)
exec(Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/stage-camera-runtime.py').read_text())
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
