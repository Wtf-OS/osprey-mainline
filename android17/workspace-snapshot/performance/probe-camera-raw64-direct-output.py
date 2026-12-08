from pathlib import Path
import runpy,time,subprocess,json,re
perf=Path(__file__).resolve().parent
f=runpy.run_path(str(perf/'probe-camera-exif-flash.py'),run_name='probe')
all_results=[]
try:
 for index,mode in enumerate(['serial','overlap','serial','overlap']):
  label='raw64-direct-output-'+str(index)+'-'+mode
  print('BEGIN',label,flush=True)
  f['shell']('sh /data/local/tmp/select-camera-raw64-direct-output.sh '+mode)
  time.sleep(5)
  f['shell']('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA')
  time.sleep(6)
  f['flash']('Lampa wyłączona')
  photos=[]
  with (perf/('camera-'+label+'.log')).open('wb') as output:
   proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=output,stderr=subprocess.STDOUT)
   try:
    for i in range(3):photos.append(f['take'](label+'-'+str(i)))
    assert len(photos)==3 and all(tuple(r['size'])==(4152,3120) for r in photos),photos
   finally:proc.terminate();proc.wait(timeout=10)
  log=(perf/('camera-'+label+'.log')).read_text(errors='replace')
  preview=[int(v) for v in re.findall(r'Preview session ready after capture in (\d+) ms',log)]
  jpeg=[int(v) for v in re.findall(r'worker-us=(\d+)',log)]
  assert len(preview)==3 and len(jpeg)==3,(label,preview,jpeg)
  assert not any(t in log for t in ['FATAL EXCEPTION','JPEG64 fallback','RAW64 disabled','still owns frame buffers','Could not access camera']),label
  assert not f['shell']('pidof jpeg64_worker raw64_worker || true').strip(),'Helper retained after still session'
  all_results.append({'mode':mode,'photos':photos,'preview_ms':preview,'jpeg_worker_us':jpeg})
  (perf/'camera-raw64-direct-output-series.json').write_text(json.dumps(all_results,indent=2)+'\n')
  print('RESULT',label,preview,jpeg,flush=True)
finally:
 print(f['shell']('sh /data/local/tmp/select-camera-raw64-direct-output.sh serial'),flush=True)
 (perf/'camera-raw64-direct-output-series.json').write_text(json.dumps(all_results,indent=2)+'\n')
