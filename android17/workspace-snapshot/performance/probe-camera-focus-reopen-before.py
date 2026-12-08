from pathlib import Path
import runpy,subprocess,time
perf=Path('android17-port/performance').resolve();f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
with (perf/'camera-focus-reopen-before.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:f['shell']('am force-stop com.android.camera2; am start -a android.media.action.STILL_IMAGE_CAMERA');time.sleep(7)
 finally:proc.terminate();proc.wait(timeout=10)
for l in (perf/'camera-focus-reopen-before.log').read_text(errors='replace').splitlines():
 if 'Osprey restored focus' in l or 'Osprey focus position' in l or 'Osprey focus selected' in l:print(l)
