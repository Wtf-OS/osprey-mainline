from pathlib import Path
import subprocess,re,time
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';perf=Path(__file__).resolve().parent;instance='/sys/kernel/tracing/instances/osprey_raw_wait';created=False;recording=False

def shell(cmd):return subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',cmd],timeout=25).decode()
try:
 shell('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am force-stop com.android.camera2; am start -a android.media.action.VIDEO_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
 time.sleep(10);shell('input tap 360 1190');recording=True;time.sleep(6)
 ps=shell('ps -A -o PID,NAME');providers=[int(l.split()[0]) for l in ps.splitlines() if l.rstrip().endswith('android.hardware.camera.provider@2.4-service')];assert len(providers)==1
 pid=providers[0];tasks=shell('for path in /proc/'+str(pid)+'/task/*; do printf "%s " "${path##*/}"; cat "$path/comm"; done')
 workers={int(m[2]):int(m[1]) for m in re.finditer(r'(\d+)\s+DebayerCpu:([0-3])\b',tasks)};assert set(workers)=={0,1,2,3},tasks
 (perf/'camera-raw-sched-workers.json').write_text(__import__('json').dumps({'provider':pid,'workers':workers},indent=2))
 switch=' || '.join('prev_pid == '+str(tid)+' || next_pid == '+str(tid) for tid in workers.values());wake=' || '.join('pid == '+str(tid) for tid in workers.values())
 shell('test ! -e '+instance+' && mkdir '+instance);created=True
 shell('echo 512 > '+instance+'/buffer_size_kb; echo mono > '+instance+'/trace_clock')
 shell("echo '"+switch+"' > "+instance+'/events/sched/sched_switch/filter')
 shell("echo '"+wake+"' > "+instance+'/events/sched/sched_wakeup/filter')
 shell('echo 1 > '+instance+'/events/sched/sched_switch/enable; echo 1 > '+instance+'/events/sched/sched_wakeup/enable; echo 1 > '+instance+'/tracing_on')
 time.sleep(5)
 shell('echo 0 > '+instance+'/tracing_on; cat '+instance+'/trace > /data/local/tmp/camera-raw-sched.trace')
 shell('input tap 360 1190');recording=False
 subprocess.run([adb,'-s','ZY2223C9DZ','pull','/data/local/tmp/camera-raw-sched.trace',str(perf/'camera-raw-sched.trace')],check=True,timeout=25)
 print(shell('ls -lt /sdcard/Movies/VID_*.mp4 | head -n 1'));print(workers)
finally:
 if created:shell('echo 0 > '+instance+'/tracing_on; rmdir '+instance)
 if recording:shell('input tap 360 1190')
