from pathlib import Path
import sys,runpy,time,subprocess,json,re
p=Path(__file__).resolve().parent;label=sys.argv[1];assert re.fullmatch('[a-z0-9-]+',label)
f=runpy.run_path(str(p/'probe-camera-exif-flash.py'),run_name='probe')
f['shell']('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA');time.sleep(7);f['flash']('Lampa wyłączona')
photos=[]
with (p/('camera-blob-transfer-'+label+'.log')).open('wb') as output:
 proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=output,stderr=subprocess.STDOUT)
 try:
  for i in range(3):photos.append(f['take']('blob-transfer-'+label+'-'+str(i)))
 finally:proc.terminate();proc.wait(timeout=10)
log=(p/('camera-blob-transfer-'+label+'.log')).read_text(errors='replace')
stages=[dict((k,int(v)) for k,v in re.findall(r'([a-z-]+)=(\d+)',line)) for line in log.splitlines() if 'JPEG transfer map-ms=' in line]
preview=[int(v) for v in re.findall(r'Preview session ready after capture in (\d+) ms',log)]
assert len(stages)==len(preview)==len(photos)==3,(stages,preview,photos)
assert all(tuple(r['size'])==(4152,3120) for r in photos)
assert not any(x in log for x in ['FATAL EXCEPTION','Fatal signal','Could not access camera'])
r={'photos':photos,'transfer':stages,'preview_ms':preview};(p/('camera-blob-transfer-'+label+'.json')).write_text(json.dumps(r,indent=2)+'\n');print(r,flush=True)
