from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/VideoModule.java')
l=p.read_text().splitlines()
for i,s in enumerate(l):
 if any(k in s for k in ['AF_MODE','focusMode','FocusMode','autoFocus']):print(i+1,s[:180])
