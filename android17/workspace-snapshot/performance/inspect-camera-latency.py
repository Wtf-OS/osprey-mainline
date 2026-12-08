from pathlib import Path
base=Path('/home/debian/osprey-port')
for file,keys in [('libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp',['timing','configure(','start(','stop(']),('libcamera-osprey/src/libcamera/software_isp/software_isp.cpp',['timing','total_us','process(']),('lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java',['Preview session ready','createCaptureSession','onImageAvailable'])]:
 p=base/file
 if not p.exists():
  print('MISSING',p);continue
 lines=p.read_text().splitlines()
 print('\nFILE',p)
 for i,l in enumerate(lines):
  if any(k in l for k in keys):print(i+1,l[:180])
