from pathlib import Path
base=Path('/home/debian/osprey-port')
for path,ranges in [('libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp',[(1825,2145)]),('lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java',[(310,480),(640,725)]),('libcamera-osprey/src/libcamera/software_isp/software_isp.cpp',[(260,360),(450,510)])]:
 lines=(base/path).read_text().splitlines()
 print('\nFILE',path)
 for a,b in ranges:
  print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(b,len(lines)))))
