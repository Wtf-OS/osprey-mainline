from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/VideoModule.java');l=p.read_text().splitlines()
for i,x in enumerate(l):
 if 'boolean onBackPressed(' in x:print('\n'.join(l[i:i+32]))
