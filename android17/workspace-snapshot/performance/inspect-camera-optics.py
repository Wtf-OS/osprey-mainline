from pathlib import Path
for rel in ['src/android/camera_capabilities.cpp','src/android/camera_device.cpp','src/android/jpeg/post_processor_jpeg.cpp']:
 p=Path('/home/debian/osprey-port/libcamera-osprey')/rel
 print('\nFILE',rel)
 for i,l in enumerate(p.read_text().splitlines()):
  if any(k in l.lower() for k in ['aperture','focal','sensitivity','iso']):print(i+1,l[:220])
