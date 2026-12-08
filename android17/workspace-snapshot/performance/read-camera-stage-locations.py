from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/android/camera_device.cpp')
lines=p.read_text().splitlines()
for a,b in [(400,445),(540,570),(850,1000),(1230,1320)]:
 print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,b)))
for p in [Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'),Path('/home/debian/osprey-port/libcamera-osprey/src/android/jpeg/encoder_libjpeg.cpp')]:
 print(p)
 for i,l in enumerate(p.read_text().splitlines()):
  if '::process(' in l or '::encode(' in l:print(i+1,l)
