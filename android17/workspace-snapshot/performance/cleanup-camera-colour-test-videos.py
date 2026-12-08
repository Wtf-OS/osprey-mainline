from pathlib import Path
import subprocess,json,re,hashlib
perf=Path(__file__).resolve().parent
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def shell(command):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',command],timeout=40,text=True)
items=[]
already_absent=[]
for name in ['colour-fused-control','colour-fused','colour-no-store','colour-control-repeat','colour-cpu-control','colour-cpu-fused','colour-cpu-fused-extra']:
 remote=json.loads((perf/('camera-'+name+'-video.json')).read_text())['phone_file']
 assert re.fullmatch(r'/sdcard/Movies/VID_\d{8}_\d{6}\.mp4',remote),remote
 local=perf/('video-'+name+'.mp4');assert local.is_file()
 with local.open('rb') as f:digest=hashlib.file_digest(f,'sha256').hexdigest()
 if shell('if test -e '+remote+'; then echo present; else echo absent; fi').strip()=='absent':
  canonical='/storage/emulated/0/Movies/'+Path(remote).name
  result=shell('content query --uri content://media/external/video/media --projection _id:_data --where "_data=\''+canonical+'\'"')
  assert not any(l.startswith('Row:') for l in result.splitlines()),result
  already_absent.append({'path':remote,'local':str(local),'sha256':digest})
  continue
 assert shell('sha256sum '+remote).split()[0]==digest,remote
 canonical=shell('readlink -f '+remote).strip()
 assert canonical=='/storage/emulated/0/Movies/'+Path(remote).name,canonical
 selection="_data='"+canonical+"'"
 result=shell('content query --uri content://media/external/video/media --projection _id:_data --where "'+selection+'"')
 rows=[l for l in result.splitlines() if l.startswith('Row:')]
 assert len(rows)==1 and canonical in rows[0],result
 item_id=int(re.search(r'_id=(\d+)',rows[0])[1])
 items.append({'path':remote,'local':str(local),'sha256':digest,'id':item_id,'bytes':local.stat().st_size})
(perf/'camera-colour-test-video-cleanup-preflight.json').write_text(json.dumps({'verified':items,'already_absent':already_absent},indent=2))
print('Remaining host/device SHA256 pairs and exact MediaStore rows verified.',flush=True)
removed=[]
try:
 for item in items:
  result=shell('content delete --uri content://media/external/video/media --where "_id='+str(item['id'])+'"')
  shell('test ! -e '+item['path'])
  query=shell('content query --uri content://media/external/video/media --projection _id --where "_id='+str(item['id'])+'"')
  assert not any(l.startswith('Row:') for l in query.splitlines()),query
  removed.append(item);print('Removed verified test video:',item['path'],flush=True)
finally:(perf/'camera-colour-test-video-cleanup.json').write_text(json.dumps(removed,indent=2))
print('Freed',sum(i['bytes'] for i in removed),'bytes; host copies retained.')
print(shell('df -h /data'))
