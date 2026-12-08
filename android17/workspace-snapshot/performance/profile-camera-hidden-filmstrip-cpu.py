from pathlib import Path
import runpy,time,subprocess,json
p=Path(__file__).resolve().parent;f=runpy.run_path(str(p/'probe-camera-exif-flash.py'),run_name='probe')
time.sleep(7);f['flash']('Lampa wyłączona')
photos=[]
with (p/'camera-capture-cpu-hidden-filmstrip-record.log').open('wb') as log:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','shell','simpleperf record -a --exclude-perf -e cpu-cycles:u -f 99 --duration 25 -o /data/local/tmp/camera-save-profile-hidden-filmstrip.data'],stdout=log,stderr=subprocess.STDOUT)
 try:
  time.sleep(1)
  for i in range(3):photos.append(f['take']('capture-cpu-hidden-filmstrip-'+str(i)))
  result=proc.wait(timeout=40);assert result==0,result
 finally:
  if proc.poll() is None:proc.terminate();proc.wait(timeout=10)
  (p/'camera-capture-cpu-hidden-filmstrip-photos.json').write_text(json.dumps(photos,indent=2)+'\n')
subprocess.run([f['adb'],'-s','ZY2223C9DZ','pull','/data/local/tmp/camera-save-profile-hidden-filmstrip.data',str(p/'camera-save-profile-hidden-filmstrip.data')],check=True)
print('CPU profile collected',flush=True)
