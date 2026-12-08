from pathlib import Path
import re,statistics,json,sys
p=Path(__file__).resolve().parent
active=False;requested=False;values=[]
log=p/(sys.argv[1] if len(sys.argv)>1 else 'camera-isp-phases.log')
for line in log.read_text().splitlines():
 if 'startVideoRecording:' in line:requested=True;active=False
 if requested and 'SoftwareIsp' in line and ' Input ' in line:active=True
 if 'stopVideoRecording' in line:active=False;requested=False
 if not active or 'Osprey phases seq=' not in line:continue
 data={k:int(v) for k,v in re.findall(r'(setup|raw|colour|nv12|filter|copy|cleanup)=(\d+)',line)}
 assert len(data)==7,line
 values.append(data)
assert len(values)>=30,len(values)
result={key:{'median_us':statistics.median(v[key] for v in values),'mean_us':statistics.mean(v[key] for v in values)} for key in values[0]};result['frames']=len(values)
result['colour_nv12_median_us']=statistics.median(v['colour']+v['nv12'] for v in values)
result['total_median_us']=statistics.median(sum(v.values()) for v in values)
log.with_suffix('.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))


