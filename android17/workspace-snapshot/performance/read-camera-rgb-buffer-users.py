from pathlib import Path
root=Path('/home/debian/osprey-port/libcamera-osprey')
for rel in ['src/libcamera/software_isp/debayer_cpu.cpp','src/libcamera/software_isp/debayer_cpu.h']:
 p=root/rel
 print('\nFILE',rel)
 for i,l in enumerate(p.read_text().splitlines()):
  if 'rgbBuffer_' in l or 'colourToNv12(' in l:print(i+1,l)
