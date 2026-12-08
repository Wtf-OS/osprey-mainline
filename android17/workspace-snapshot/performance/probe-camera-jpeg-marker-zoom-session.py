from pathlib import Path
import runpy,time,subprocess,json
perf=Path('android17-port/performance').resolve()
f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
f['shell']('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA')
time.sleep(9)
with (perf/'camera-jpeg-marker-zoom-session-device.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 results=[]
 try:
  results.append(f['take']('jpeg-marker-zoom-before'))
  f['shell']('sh /data/local/tmp/probe-camera-pinch.sh');time.sleep(3)
  (perf/'camera-jpeg-marker-zoom-session-after-gesture.txt').write_text(f['shell']('dumpsys media.camera'))
  results.append(f['take']('jpeg-marker-zoom-after'))
  original=f['take'].__globals__['shell']
  def during_capture(command):
   if command=='input tap 360 1190':command+='; sleep 0.2; sh /data/local/tmp/probe-camera-pinch-inward.sh'
   return original(command)
  f['take'].__globals__['shell']=during_capture
  results.append(f['take']('jpeg-marker-zoom-during'))
  f['take'].__globals__['shell']=original
  results.append(f['take']('jpeg-marker-zoom-recovery'))
 finally:
  proc.terminate();proc.wait(timeout=10)
  (perf/'camera-jpeg-marker-zoom-session-device.json').write_text(json.dumps(results,indent=2))
  f['shell']('sh /data/local/tmp/probe-camera-pinch-inward.sh')
log=(perf/'camera-jpeg-marker-zoom-session-device.log').read_text(errors='replace')
for term in ['FATAL EXCEPTION','not part of this session','Could not access camera','Preview session ready after capture','JPEG save completed']:
 rows=[l for l in log.splitlines() if term in l];print(term,len(rows));print('\n'.join(rows[-4:]))
assert len(results)==4 and all(r['size']==(4152,3120) for r in results)
assert not any(t in log for t in ['FATAL EXCEPTION','not part of this session'])
