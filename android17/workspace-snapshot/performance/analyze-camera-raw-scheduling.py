from pathlib import Path
import re,json,statistics,collections
p=Path(__file__).resolve().parent;trace=(p/'camera-raw-sched.trace').read_text();ids={int(v) for v in json.loads((p/'camera-raw-sched-workers.json').read_text())['workers'].values()}
m=re.search(r'entries-in-buffer/entries-written:\s*(\d+)/(\d+)',trace);assert m and m[1]==m[2]
state={};jobs=[];replacements=collections.Counter();switch_states=collections.Counter();wakers=collections.Counter()
for line in trace.splitlines():
 t=re.search(r'\s(\d+\.\d+): sched_(switch|wakeup): (.*)',line)
 if not t:continue
 ts=float(t[1]);body=t[3]
 if t[2]=='wakeup':
  m=re.search(r'comm=(.*?) pid=(\d+) prio=',body);assert m
  pid=int(m[2]);assert pid in ids
  caller=line.split('[')[0].strip().rsplit('-',1)[0];wakers[caller]+=1
  if pid not in state:state[pid]={'wake':ts,'run':0.0,'wait':0.0,'slices':0}
  continue
 m=re.search(r'prev_comm=(.*?) prev_pid=(\d+) prev_prio=(\d+) prev_state=(\S+) ==> next_comm=(.*?) next_pid=(\d+) next_prio=(\d+)',body);assert m,body
 prev,nextpid=int(m[2]),int(m[6]);status=m[4]
 if prev in ids:
  switch_states[status]+=1;s=state.get(prev)
  if s and 'in' in s:
   assert ts>=s['in'];s['run']+=ts-s.pop('in');s['slices']+=1
   if status.startswith('R'):s['out']=ts;replacements[(m[5],int(m[7]))]+=1
   else:
    s['end']=ts
    if s.get('first') is not None:jobs.append(s)
    del state[prev]
 if nextpid in ids:
  s=state.get(nextpid)
  if s:
   if 'out' in s:s['wait']+=ts-s.pop('out')
   if 'first' not in s:s['first']=ts;s['wake_delay']=ts-s['wake']
   s['in']=ts
assert len(jobs)>30,len(jobs)
def summary(key):
 data=[v[key]*1000 for v in jobs];return {'median_ms':statistics.median(data),'mean_ms':statistics.mean(data)}
for job in jobs:job['active']=job['end']-job['first']
result={'complete_wake_to_sleep_jobs':len(jobs),'on_cpu':summary('run'),'runnable_wait':summary('wait'),'initial_wake_delay':summary('wake_delay'),'active':summary('active'),'mean_slices':statistics.mean(j['slices'] for j in jobs),'switch_out_states':dict(switch_states),'wakers':dict(wakers),'first_replacements':[{'comm':k[0],'priority':k[1],'count':v} for k,v in replacements.most_common(12)]}
(p/'camera-raw-sched-analysis.json').write_text(json.dumps(result,indent=2));print(json.dumps(result,indent=2))
