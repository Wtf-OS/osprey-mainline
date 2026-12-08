from pathlib import Path
import subprocess
r=Path('/home/debian/osprey-port')
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
for repo,name in [('lineage/packages/apps/Camera2','camera2-preview-sessions.patch'),('libcamera-osprey','libcamera-preview-sessions.patch')]:
 (w/name).write_bytes(subprocess.check_output(['git','-C',str(r/repo),'diff']))
 subprocess.run(['git','-C',str(r/repo),'diff','--check'],check=True)
