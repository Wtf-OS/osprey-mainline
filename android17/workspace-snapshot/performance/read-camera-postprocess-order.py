from pathlib import Path
for path,ranges in [('/home/debian/osprey-port/libcamera-osprey/src/android/camera_device.cpp',[(1310,1465)]),('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java',[(475,640)])]:
 lines=Path(path).read_text().splitlines();print('\nFILE',path)
 for a,b in ranges: print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(b,len(lines)))))
