from pathlib import Path
base=Path('/home/debian/osprey-port/libcamera-osprey')
for path,ranges in [('src/android/camera_device.cpp',[(750,850)]),('src/libcamera/software_isp/debayer_cpu.cpp',[(1130,1220),(1400,1435)]),('src/android/jpeg/encoder_libjpeg.cpp',[(325,395)])]:
 lines=(base/path).read_text().splitlines();print('\nFILE',path)
 for a,b in ranges:print('\n'.join(f'{i+1}: {lines[i]}' for i in range(a-1,min(b,len(lines)))))
