from pathlib import Path
import re,statistics,json,sys
p=Path(__file__).resolve().parent
log=p/(sys.argv[1] if len(sys.argv)>1 else 'camera-video-stage-profile.log');s=log.read_text().splitlines();active=False;frames={};isp=[];ys=[]
for line in s:
 if 'startVideoRecording:' in line: active=True
 if 'stopVideoRecording' in line: active=False
 if not active: continue
 t=re.search(r'\d\d-\d\d (\d+):(\d+):(\d+\.\d+)',line)
 if not t:continue
 end=int(t[1])*3600+int(t[2])*60+float(t[3])
 m=re.search(r'Osprey video ISP sequence=(\d+) us=(\d+)',line)
 if m:
  seq,us=map(int,m.groups());frames.setdefault(seq,{})['isp']={'end':end,'us':us};isp.append(us)
 m=re.search(r'Osprey video YUV sequence=(\d+) stream=(\S+) us=(\d+)',line)
 if m:
  seq=int(m[1]);us=int(m[3]);frames.setdefault(seq,{}).setdefault('yuv',[]).append({'end':end,'us':us,'stream':m[2]});ys.append(us)
paired=[v for v in frames.values() if 'isp' in v and len(v.get('yuv',[]))==2]
assert len(paired)>=30,len(paired)
def summary(v):return {'n':len(v),'median':statistics.median(v),'mean':statistics.mean(v),'min':min(v),'max':max(v)}
result={'isp_us':summary([v['isp']['us'] for v in paired]),'yuv_us':summary([o['us'] for v in paired for o in v['yuv']]),'paired_frames':len(paired),'isp_to_last_yuv_ms':summary([(max(o['end'] for o in v['yuv'])-v['isp']['end'])*1000 for v in paired]),'isp_to_yuv_start_ms':summary([(min(o['end']-o['us']/1e6 for o in v['yuv'])-v['isp']['end'])*1000 for v in paired])}
log.with_suffix('.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))


