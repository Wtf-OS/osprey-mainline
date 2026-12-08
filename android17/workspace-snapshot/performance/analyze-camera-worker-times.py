from pathlib import Path
import re,json,statistics
p=Path(__file__).resolve().parent;result={}
for variant,filename in [('four','camera-worker-times.log'),('nice','camera-worker-nice.log'),('three','camera-worker-three.log'),('affinity','camera-worker-affinity.log')]:
 active=False;requested=False;rows=[]
 for line in (p/filename).read_text().splitlines():
  if 'startVideoRecording:' in line:requested=True;active=False
  if requested and 'SoftwareIsp' in line and ' Input ' in line:active=True
  if 'stopVideoRecording' in line:active=False;requested=False
  if not active:continue
  m=re.search(r'Osprey worker id=(\d+) rows=(\d+) wall_us=(\d+) cpu_us=(\d+)',line)
  if m:rows.append(tuple(map(int,m.groups())))
 assert len(rows)>=6,(variant,len(rows))
 result[variant]={'blocks':len(rows),'rows':sorted({r[1] for r in rows}),'mean_wall_us':statistics.mean(r[2] for r in rows),'mean_cpu_us':statistics.mean(r[3] for r in rows),'mean_offcpu_us':statistics.mean(r[2]-r[3] for r in rows)}
(p/'camera-worker-times.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
