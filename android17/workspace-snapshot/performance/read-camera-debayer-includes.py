from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
print('\n'.join(p.read_text().splitlines()[:36]))
