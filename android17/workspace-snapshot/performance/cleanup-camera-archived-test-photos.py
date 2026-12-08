from pathlib import Path
import subprocess,hashlib,json,re
perf=Path(__file__).resolve().parent
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
def shell(c):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',c],timeout=60,text=True)
assert shell('readlink -f /sdcard/Pictures').strip()=='/storage/emulated/0/Pictures'
# Only byte-identical copies of camera-probe artifacts in this task directory qualify.
host={}
for p in sorted(perf.glob('photo-*.jpg')):
 with p.open('rb') as f:d=hashlib.file_digest(f,'sha256').hexdigest()
 host.setdefault(d,p)
paths=shell('ls /sdcard/Pictures/IMG_*.jpg').splitlines()
assert all(re.fullmatch(r'/sdcard/Pictures/IMG_\d{8}_\d{6}\.jpg',p) for p in paths)
# Keep the newest frames available for the user, including the current lit target.
paths=sorted(paths)[:-12]
selected=[];total=0
for offset in range(0,len(paths),25):
 rows=shell('sha256sum '+' '.join(paths[offset:offset+25])).splitlines()
 assert len(rows)==len(paths[offset:offset+25])
 for row in rows:
  d,path=row.split();assert path in paths and re.fullmatch('[0-9a-f]{64}',d)
  if d in host:
   local=host[d];selected.append({'path':path,'local':str(local),'sha256':d,'bytes':local.stat().st_size});total+=local.stat().st_size
 if total>=250*1024*1024:break
assert selected,'No archived test-photo hashes match; nothing to delete'
for offset in range(0,len(selected),25):
 group=selected[offset:offset+25]
 canonical=['/storage/emulated/0/Pictures/'+Path(i['path']).name for i in group]
 selection='_data IN ('+','.join("'"+p+"'" for p in canonical)+')'
 rows=shell('content query --uri content://media/external/images/media --projection _id:_data --where "'+selection+'"').splitlines()
 found={}
 for row in rows:
  if row.startswith('Row:'):
   m=re.search(r'_id=(\d+), _data=(.+)$',row);assert m,row
   assert m[2] in canonical and m[2] not in found;found[m[2]]=int(m[1])
 assert len(found)==len(group),(len(found),len(group))
 for item,path in zip(group,canonical):item['id']=found[path]
(perf/'camera-archived-test-photos-preflight.json').write_text(json.dumps(selected,indent=2))
print('Verified',len(selected),'exact archived camera-test photos;',total,'bytes',flush=True)
removed=[]
try:
 for offset in range(0,len(selected),20):
  group=selected[offset:offset+20]
  fresh={p:d for d,p in (r.split() for r in shell('sha256sum '+' '.join(i['path'] for i in group)).splitlines())}
  assert all(fresh[i['path']]==i['sha256'] for i in group)
  ids=','.join(str(i['id']) for i in group)
  shell('content delete --uri content://media/external/images/media --where "_id IN ('+ids+')"')
  for item in group:
   shell('test ! -e '+item['path']);removed.append(item)
  rows=shell('content query --uri content://media/external/images/media --projection _id --where "_id IN ('+ids+')"')
  assert not any(r.startswith('Row:') for r in rows.splitlines()),rows
  print('Archived photo files removed:',len(removed),flush=True)
finally:(perf/'camera-archived-test-photos-removed.json').write_text(json.dumps(removed,indent=2))
print('Freed',sum(i['bytes'] for i in removed),'bytes; all exact host originals retained')
print(shell('df -h /data'))
