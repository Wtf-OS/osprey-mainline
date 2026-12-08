from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp');l=p.read_text().splitlines();print('\n'.join(f'{i+1}: {l[i]}' for i in range(1285,1330)))
