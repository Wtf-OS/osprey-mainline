from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/util/Settings3A.java')
if not p.exists():
 for q in Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src').rglob('Settings3A.java'):p=q
for i,l in enumerate(p.read_text().splitlines()):
 if 'FOCUS' in l or 'FocusHold' in l or 'focus_hold' in l:print(i+1,l)
