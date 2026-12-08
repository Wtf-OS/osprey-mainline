from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
l=p.read_text().splitlines()
for i,s in enumerate(l):
 if 'acquireDevice' in s or 'releaseDevice' in s or 'focusState_' in s and i>2150:print(i+1,s)
p=Path('/home/debian/osprey-port/libcamera-osprey/src/android/camera_device.cpp')
l=p.read_text().splitlines()
for i,s in enumerate(l):
 if 'CameraDevice::open' in s: print('\n'.join(f'{j+1}: {l[j]}' for j in range(i,i+45)))
