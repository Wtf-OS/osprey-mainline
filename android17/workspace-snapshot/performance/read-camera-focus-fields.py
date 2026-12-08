from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
l=p.read_text().splitlines();print('\n'.join(l[388:413]))
