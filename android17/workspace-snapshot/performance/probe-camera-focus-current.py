from pathlib import Path
import runpy,time,subprocess,json
perf=Path('android17-port/performance').resolve();f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
with (perf/'camera-focus-current-scan.log').open('wb') as out:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=out,stderr=subprocess.STDOUT)
 try:
  f['shell']('input tap 360 470');time.sleep(8)
  r=f['take']('focus-current-scan')
  (perf/'camera-focus-current-scan.json').write_text(json.dumps(r,indent=2))
 finally:proc.terminate();proc.wait(timeout=10)
for l in (perf/'camera-focus-current-scan.log').read_text(errors='replace').splitlines():
 if 'Osprey focus' in l:print(l)
