from pathlib import Path
import runpy,time,subprocess,json,re
p=Path(__file__).resolve().parent;f=runpy.run_path(str(p/'probe-camera-exif-flash.py'),run_name='probe');results=[]
for index,mode in enumerate(['baseline','hidden','baseline','hidden']):
 apk=p/('Camera2-before-hidden-filmstrip.apk' if mode=='baseline' else 'Camera2-scoped.apk')
 print('BEGIN',index,mode,flush=True)
 subprocess.run([f['adb'],'-s','ZY2223C9DZ','install','-r',str(apk)],check=True,timeout=60)
 f['shell']('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA');time.sleep(7)
 f['flash']('Lampa wyłączona');label='hidden-filmstrip-'+str(index)+'-'+mode;photos=[]
 with (p/('camera-'+label+'.log')).open('wb') as log:
  proc=subprocess.Popen([f['adb'],'-s','ZY2223C9DZ','logcat','-v','threadtime','-T','1'],stdout=log,stderr=subprocess.STDOUT)
  try:
   for i in range(3):photos.append(f['take'](label+'-'+str(i)))
  finally:proc.terminate();proc.wait(timeout=10)
 text=(p/('camera-'+label+'.log')).read_text(errors='replace')
 preview=[int(v) for v in re.findall(r'Preview session ready after capture in (\d+) ms',text)]
 saves=[int(v) for v in re.findall(r'JPEG save completed in (\d+) ms',text)]
 assert len(photos)==3 and len(preview)==3 and len(saves)==3,(mode,photos,preview,saves)
 assert all(tuple(x['size'])==(4152,3120) for x in photos)
 assert not any(v in text for v in ['FATAL EXCEPTION','Could not access camera','Could not write file','still owns frame buffers'])
 results.append({'mode':mode,'preview_ms':preview,'save_ms':saves,'photos':photos})
 (p/'camera-hidden-filmstrip-series.json').write_text(json.dumps(results,indent=2)+'\n');print('RESULT',mode,preview,saves,flush=True)
