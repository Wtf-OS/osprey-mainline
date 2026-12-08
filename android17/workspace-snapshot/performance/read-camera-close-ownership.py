from pathlib import Path
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
l=p.read_text().splitlines()
for a,b in [(90,245),(740,890)]:
 print('\n'.join(f'{i+1}: {l[i]}' for i in range(a-1,min(b,len(l)))))
