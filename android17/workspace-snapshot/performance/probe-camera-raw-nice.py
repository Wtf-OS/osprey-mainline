from pathlib import Path
import subprocess,re,time
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';p=Path(__file__).resolve().parent;assigned=[];recording=False

def shell(cmd):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',cmd],timeout=25).decode()
try:
 shell('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; input tap 360 1190');recording=True;time.sleep(6)
 ps=shell('ps -A -o PID,NAME');pid=[int(l.split()[0]) for l in ps.splitlines() if l.rstrip().endswith('android.hardware.camera.provider@2.4-service')];assert len(pid)==1;pid=pid[0]
 tasks=shell('for path in /proc/'+str(pid)+'/task/*; do printf "%s " "${path##*/}"; cat "$path/comm"; done');workers={int(m[2]):int(m[1]) for m in re.finditer(r'(\d+)\s+DebayerCpu:([0-3])\b',tasks)};assert set(workers)=={0,1,2,3}
 priorities=shell('ps -T -p '+str(pid)+' -o TID,NI');nice={int(l.split()[0]):int(l.split()[1]) for l in priorities.splitlines()[1:]};assert all(nice[tid]==0 for tid in workers.values())
 for tid in workers.values():shell('renice -n -10 -p '+str(tid));assigned.append(tid)
 print(shell('ps -T -p '+str(pid)+' -o TID,NI,NAME'));time.sleep(9)
 shell('input tap 360 1190');recording=False;time.sleep(3);print(shell('ls -lt /sdcard/Movies/VID_*.mp4 | head -n 1'))
finally:
 if recording:shell('input tap 360 1190')
 # Recording reconfiguration destroys its RAW workers. Restore any that survived.
 for tid in assigned:
  try:
   if 'DebayerCpu:' in shell('cat /proc/'+str(tid)+'/comm'):shell('renice -n 10 -p '+str(tid))
  except subprocess.CalledProcessError:pass
