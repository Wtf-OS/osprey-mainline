from pathlib import Path
import runpy,subprocess,time,re,json,xml.etree.ElementTree as ET
perf=Path(__file__).resolve().parent;f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
def count():
 s=f['shell']('dumpsys media.camera');m=re.search(r'Number of camera devices: (\d+)',s);assert m,s[:300];return int(m[1])
assert count()==2,'Normal camera registration not ready'
with (perf/'camera-startup-id-zero-device.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  f['shell']('am force-stop com.android.camera2; stop vendor.camera-provider-2-4')
  for i in range(10):
   if count()==0:break
   time.sleep(.5)
  assert count()==0,'Provider is still published; do not claim zero-camera test'
  f['shell']('am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity');time.sleep(3)
  f['shell']('screencap -p /data/local/tmp/camera-startup-id-zero.png')
  subprocess.run([f['adb'],'-s','ZY2223C9DZ','pull','/data/local/tmp/camera-startup-id-zero.png',str(perf/'camera-startup-id-zero.png')],check=True,timeout=30)
  f['shell']('uiautomator dump /data/local/tmp/camera-startup-id-zero.xml')
  xml=f['shell']('cat /data/local/tmp/camera-startup-id-zero.xml');(perf/'camera-startup-id-zero.xml').write_text(xml)
  # Dismiss the existing fatal-access dialog to exercise normal activity teardown.
  button=next((n for n in ET.fromstring(xml).iter('node') if n.get('resource-id')=='android:id/button1'),None)
  assert button is not None,'Expected standard access-error dialog'
  assert button.get('text')=='ZAMKNIJ','Do not press a report/share action'
  bounds=list(map(int,re.findall(r'\d+',button.get('bounds',''))));assert len(bounds)==4 and 0<=bounds[0]<bounds[2]<=720 and 0<=bounds[1]<bounds[3]<=1280
  f['shell']('input tap '+str((bounds[0]+bounds[2])//2)+' '+str((bounds[1]+bounds[3])//2));time.sleep(2)
 finally:
  f['shell']('am force-stop com.android.camera2; start vendor.camera-provider-2-4')
  proc.terminate();proc.wait(timeout=10)
for i in range(30):
 if count()==2:break
 time.sleep(.5)
assert count()==2,'Provider did not republish both cameras'
s=(perf/'camera-startup-id-zero-device.log').read_text(errors='replace')
assert 'Selected camera is not available:' in s,'New guard did not run'
assert not any(x in s for x in ['FATAL EXCEPTION','ArrayIndexOutOfBoundsException']), 'Startup or teardown crashed'
print('Real zero-camera launch showed standard dialog and closed without exception; both cameras restored',flush=True)
with (perf/'camera-startup-id-restored-device.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  f['shell']('am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity');time.sleep(12)
  r=f['take']('startup-id-restored');(perf/'camera-startup-id-restored.json').write_text(json.dumps(r,indent=2))
 finally:proc.terminate();proc.wait(timeout=10)
s=(perf/'camera-startup-id-restored-device.log').read_text(errors='replace')
assert r['size']==(4152,3120) and abs(float(r['focal'])-3.64)<.002
assert not any(x in s for x in ['FATAL EXCEPTION','Buffer was not locked','Failed to unlock','Osprey still phases'])
print('Final13MP shot decodes with stock optics; temporary still timing absent')
