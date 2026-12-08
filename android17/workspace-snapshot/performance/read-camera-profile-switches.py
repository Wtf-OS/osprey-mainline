from pathlib import Path
base=Path('/home/debian/osprey-port/libcamera-osprey')
for rel in ['src/android/jpeg/encoder_libjpeg.cpp','src/libcamera/software_isp/debayer_cpu.cpp','src/android/camera_device.cpp']:
 lines=(base/rel).read_text().splitlines()
 print('\nFILE',rel)
 for i,l in enumerate(lines):
  if any(k in l for k in ['getenv','property_get','profil','raw_us','total_us','encode_us','configureStreams','startCamera','stopCamera']):
   print('\n'.join(f'{j+1}: {lines[j]}' for j in range(max(0,i-2),min(len(lines),i+4))))
