from pathlib import Path
import runpy,subprocess,time,json
p=Path(__file__).resolve().parent
h=runpy.run_path(str(p/'probe-camera-exif-flash.py'),run_name='probe')
a=[h['adb'],'-s','ZY2223C9DZ']
assert h['shell']('getenforce').strip()=='Enforcing'
before=h['shell']('pidof android.hardware.camera.provider@2.4-service').strip()
with (p/'camera-raw64-fault.log').open('wb') as out:
 log=subprocess.Popen(a+['logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  subprocess.run(a+['shell','sh','/data/local/tmp/select-camera-raw64-fault.sh','fault'],check=True,timeout=30)
  h['shell']('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA')
  time.sleep(8)
  photo=h['take']('raw64-timeout-fallback')
  assert photo['size']==(4152,3120),photo
  after=h['shell']('pidof android.hardware.camera.provider@2.4-service').strip()
  assert after==before,(before,after)
 finally:
  subprocess.run(a+['shell','sh','/data/local/tmp/select-camera-raw64-fault.sh','good'],check=True,timeout=30)
  log.terminate();log.wait(timeout=10)
s=(p/'camera-raw64-fault.log').read_text(errors='replace')
assert 'RAW64 disabled for stream: -110' in s
assert not any(x in s for x in ['FATAL EXCEPTION','Fatal signal','RAW64 still owns'])
(p/'camera-raw64-fault.json').write_text(json.dumps({'photo':photo,'provider_pid':before,'timeout_fallback':True,'proper_worker_restored':True},indent=2))
print('Actual camera-domain timeout: child killed, provider survived, 13MP JPEG saved, good worker restored')
