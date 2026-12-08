from pathlib import Path
import subprocess,re,time
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';perf=Path(__file__).resolve().parent
assigned=[]
def shell(command):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',command],timeout=20).decode()
try:
 shell('logcat -b main -G 1M; logcat -c; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; input tap 360 1190')
 time.sleep(6)
 log=shell('logcat -d -s libcamera:I');workers={}
 for line in log.splitlines():
  m=re.search(r'Osprey worker id=(\d+) rows=180',line)
  if m:
   fields=line.split();workers[int(m[1])]=(int(fields[2]),int(fields[3]))
 assert set(workers)=={0,1,2,3},workers
 assert len({pid for pid,tid in workers.values()})==1
 for index,(pid,tid) in workers.items():
  status=shell('cat /proc/'+str(pid)+'/task/'+str(tid)+'/status')
  assert re.search(r'Tgid:\s*'+str(pid)+r'\b',status)
  assert re.search(r'Cpus_allowed_list:\s*0-3\b',status)
 for index,(pid,tid) in workers.items():
  print(shell('taskset -p '+format(1<<index,'x')+' '+str(tid)).strip());assigned.append(tid)
 shell('log -t OspreyPerf "RAW affinity enabled"')
 time.sleep(9)
 for tid in assigned:print(shell('taskset -p f '+str(tid)).strip())
 assigned=[]
 shell('log -t OspreyPerf "RAW affinity restored"; input tap 360 1190; sleep 1; logcat -d > /data/local/tmp/camera-worker-affinity.log; logcat -b main -G 64K')
 print(shell('ls -lt /sdcard/Movies/VID_*.mp4 | head -n 1'))
except Exception:
 for tid in assigned:
  try:shell('taskset -p f '+str(tid))
  except Exception:pass
 shell('logcat -b main -G 64K')
 raise
