from pathlib import Path
import subprocess,hashlib,re,shlex,json
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';perf=Path(__file__).resolve().parent
assets={
'VID_20261014_205129.mp4':'video-isp-phases-baseline.mp4',
'VID_20261014_205533.mp4':'video-colour-fused-profile.mp4',
'VID_20261014_210327.mp4':'video-colour-fused-production.mp4',
'VID_20261014_211733.mp4':'video-raw10-neon-first.mp4',
'VID_20261014_211949.mp4':'video-raw10-neon-repeat.mp4',
'VID_20261014_212245.mp4':'video-raw10-scalar-restored.mp4',
'VID_20261014_212815.mp4':'video-worker-times-baseline.mp4',
'VID_20261014_213542.mp4':'video-worker-nice.mp4',
'VID_20261014_214124.mp4':'video-worker-three.mp4',
'VID_20261014_214711.mp4':'video-worker-affinity.mp4',
'VID_20261014_220329.mp4':'video-raw-nice10.mp4'}
def shell(cmd):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',cmd],timeout=25).decode().strip()
shell('am force-stop com.android.camera2; stop vendor.camera-provider-2-4')
manifest=[]
try:
 for name,local in assets.items():
  path=perf/local;assert path.is_file();digest=hashlib.sha256(path.read_bytes()).hexdigest();remote='/sdcard/Movies/'+name
  if shell('test -e '+shlex.quote(remote)+' && echo exists || echo absent')=='absent':
   manifest.append({'name':name,'archive':local,'bytes':path.stat().st_size,'sha256':digest,'status':'already_absent'});continue
  actual=shell('sha256sum '+shlex.quote(remote)).split()[0];assert actual==digest,(name,actual,digest)
  where="_display_name = '"+name+"' AND relative_path = 'Movies/'"
  uri='content://media/external_primary/video/media';query=shell('content query --uri '+uri+' --projection _id:_display_name:_size:relative_path --where '+shlex.quote(where))
  assert len(re.findall(r'Row:\s*\d+',query))==1,(name,query)
  assert '_size='+str(path.stat().st_size) in query,(name,query)
  ident=int(re.search(r'_id=(\d+)',query)[1]);result=shell('/data/local/tmp/camera-shell-uid /system/bin/content delete --uri '+uri+'/'+str(ident))
  # This platform's content command returns no text on successful delete.
  assert 'Row:' not in shell('content query --uri '+uri+'/'+str(ident))
  assert shell('test ! -e '+shlex.quote(remote)+' && echo removed')=='removed'
  manifest.append({'name':name,'archive':local,'bytes':path.stat().st_size,'sha256':digest,'media_id':ident})
  (perf/'camera-test-videos-removed.json').write_text(json.dumps(manifest,indent=2))
 print('Archived-and-verified own test videos removed:',len(manifest),'bytes:',sum(v['bytes'] for v in manifest));print(shell('df -h /data'))
finally:shell('start vendor.camera-provider-2-4')

