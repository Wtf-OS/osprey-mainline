import runpy,json,time,subprocess
from pathlib import Path
p=Path('android17-port/performance/probe-camera-exif-flash.py').resolve()
f=runpy.run_path(str(p),run_name='probe')
logpath=p.parent/'camera-jpeg-unlock-device.log'
results=[]
with logpath.open('wb') as output:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=output,stderr=subprocess.STDOUT)
 try:
  time.sleep(1)
  for i in range(1,4): results.append(f['take']('jpeg-unlock-live-'+str(i)))
 finally:
  proc.terminate();proc.wait(timeout=10)
  (p.parent/'camera-jpeg-unlock-device.json').write_text(json.dumps(results,indent=2))
log=logpath.read_text(errors='replace')
for needle in ['Buffer was not locked','Failed to unlock','Preview session ready after capture','JPEG save completed','FATAL EXCEPTION']:
 lines=[x for x in log.splitlines() if needle in x]
 print(needle,len(lines));print('\n'.join(lines[-5:]))
assert not any(x in log for x in ['Buffer was not locked','Failed to unlock'])
assert len(results)==3 and all(x['size']==(4152,3120) for x in results)
