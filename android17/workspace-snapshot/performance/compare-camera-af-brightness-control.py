from pathlib import Path
import subprocess,time
perf=Path(__file__).resolve().parent
src='/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp'
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
remote='/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance'
def run(c):
 subprocess.run(c,check=True,timeout=120,stdout=log,stderr=subprocess.STDOUT)
def deploy(label):
 for c in [
 ['wsl','-d','Debian','--','/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin/ninja','-C','/home/debian/osprey-port/libcamera-a16-build-arm','-j4','src/android/libcamera-hal.so','src/ipa/softisp/ipa_softisp.so'],
 ['wsl','-d','Debian','--','/home/debian/osprey-port/mesa-tools/bin/meson','install','-C','/home/debian/osprey-port/libcamera-a16-build-arm','--no-rebuild','--destdir','/home/debian/osprey-port/libcamera-a16-stage'],
 ['wsl','-d','Debian','--','python3',remote+'/stage-camera-parallel-nv12.py',label+'-hashes.json'],
 [adb,'-s','ZY2223C9DZ','push',str(perf/'camera-runtime-preview'),'/data/local/tmp/'],
 [adb,'-s','ZY2223C9DZ','shell','sh /data/local/tmp/install-camera-preview-runtime.sh'],
 ['python',str(perf/'verify-camera-fps-runtime.py'),label+'-hashes.json']]: run(c)
def frame(label):
 run([adb,'-s','ZY2223C9DZ','shell','am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity'])
 time.sleep(13)
 run([adb,'-s','ZY2223C9DZ','shell','screencap -p /data/local/tmp/'+label+'.png'])
 run([adb,'-s','ZY2223C9DZ','pull','/data/local/tmp/'+label+'.png',str(perf/(label+'.png'))])
with (perf/'camera-af-brightness-control-compare.log').open('w') as log:
 # Copy current source before switching; restore in finally even if the probe fails.
 run(['wsl','-d','Debian','--','cp',src,remote+'/simple-af-brightness-candidate.cpp'])
 try:
  run(['wsl','-d','Debian','--','cp',remote+'/simple-before-af-brightness.cpp',src])
  deploy('camera-af-brightness-control')
  frame('camera-af-brightness-control')
 finally:
  run(['wsl','-d','Debian','--','cp',remote+'/simple-af-brightness-candidate.cpp',src])
  deploy('camera-af-brightness')
 frame('camera-af-brightness-restored')
print('Control comparison complete; candidate source and six product/phone files restored')
