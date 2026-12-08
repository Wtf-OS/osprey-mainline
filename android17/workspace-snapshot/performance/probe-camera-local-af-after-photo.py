from pathlib import Path
import runpy,time,subprocess,json
perf=Path('android17-port/performance').resolve();f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
with (perf/'camera-local-af-after-photo.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  f['shell']('log -t AFScanCheck AFTER_PHOTO; input tap 360 470');time.sleep(5)
  r=f['take']('local-af-after-photo');(perf/'camera-local-af-after-photo.json').write_text(json.dumps(r,indent=2))
 finally:proc.terminate();proc.wait(timeout=10)
for l in (perf/'camera-local-af-after-photo.log').read_text(errors='replace').splitlines():
 if 'Osprey focus position ' in l or 'Osprey focus selected' in l or ('AFScanCheck' in l and 'I AFScanCheck' in l):print(l)
