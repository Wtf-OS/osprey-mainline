from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
l=p.read_text().splitlines()
for a,b in [(1170,1330),(850,1010)]:print('\n'.join(f'{i+1}: {l[i]}' for i in range(a-1,b)))
