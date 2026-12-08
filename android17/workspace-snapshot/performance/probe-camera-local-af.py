from pathlib import Path
import runpy,time,subprocess,json
perf=Path('android17-port/performance').resolve();f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
f['shell']('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA');time.sleep(9)
with (perf/'camera-local-af-device.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  for i in range(1,4):
   f['shell']('log -t AFScanCheck RUN'+str(i)+'; input tap 360 470');time.sleep(5)
  result=f['take']('local-af')
  (perf/'camera-local-af-device.json').write_text(json.dumps(result,indent=2))
 finally:proc.terminate();proc.wait(timeout=10)
for l in (perf/'camera-local-af-device.log').read_text(errors='replace').splitlines():
 if 'Osprey focus ' in l or 'AFScanCheck' in l:print(l)
