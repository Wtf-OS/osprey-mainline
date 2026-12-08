from pathlib import Path
import runpy,subprocess,time,json,re
perf=Path('android17-port/performance').resolve();f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
results=[]
with (perf/'camera-focus-reopen-after.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  for i in range(1,3):
   f['shell']('am force-stop com.android.camera2; log -t AFReopenCheck OPEN'+str(i)+'; am start -a android.media.action.STILL_IMAGE_CAMERA');time.sleep(8)
   f['shell']('log -t AFReopenCheck PHOTO'+str(i))
   results.append(f['take']('af-reopen-'+str(i)))
 finally:
  proc.terminate();proc.wait(timeout=10)
  (perf/'camera-focus-reopen-after.json').write_text(json.dumps(results,indent=2))
log=(perf/'camera-focus-reopen-after.log').read_text(errors='replace')
for l in log.splitlines():
 if any(t in l for t in ['Osprey focus position 0 contrast','Osprey focus selected','Osprey restored focus','I AFReopenCheck']):print(l)
for i in range(1,3):
 a=log.index('I AFReopenCheck: OPEN'+str(i));b=log.index('I AFReopenCheck: PHOTO'+str(i),a)
 assert 'Osprey focus position 0 contrast' in log[a:b]
 tail=log[b:log.find('I AFReopenCheck: OPEN'+str(i+1),b) if i==1 else len(log)]
 assert 'Osprey restored focus' in tail
 segment=log[a:log.find('I AFReopenCheck: OPEN'+str(i+1),b) if i==1 else len(log)]
 assert segment.index('Osprey focus selected') < segment.index('Osprey restored focus')
assert not any(t in log for t in ['FATAL EXCEPTION','Buffer was not locked','Failed to unlock'])
print('Both complete camera opens refocus; stream switches retain focus; both13MP files decode.')
