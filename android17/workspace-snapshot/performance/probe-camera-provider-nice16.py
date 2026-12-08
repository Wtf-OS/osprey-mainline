from pathlib import Path
import subprocess,re,time
adb=r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe';perf=Path(__file__).resolve().parent
result=subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','ps -AT -o PID,TID,NI,NAME'],timeout=20).decode()
rows=[]
for line in result.splitlines():
 if line.rstrip().endswith('android.hardware.camera.provider@2.4-service'):
  fields=line.split();pid,tid,nice=map(int,fields[:3]);rows.append((pid,tid,nice))
assert rows and len({r[0] for r in rows})==1
assert all(r[2]==0 for r in rows),rows
(perf/'camera-nice-before.txt').write_text(result)
command='renice -n -16 -p '+' '.join(str(tid) for _,tid,_ in rows)
print(subprocess.check_output([adb,'-s','ZY2223C9DZ','shell',command],timeout=20).decode())
print(subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','ps -T -p '+str(rows[0][0])+' -o TID,NI,NAME'],timeout=20).decode())

