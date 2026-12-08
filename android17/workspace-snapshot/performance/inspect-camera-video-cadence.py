from pathlib import Path
base=Path('/home/debian/osprey-port/libcamera-osprey')
for p in base.glob('src/libcamera/software_isp/*bench*'):
 print('\nFILE',p);print(p.read_text()[:9000])
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/camera-local-af-video-live.log')
lines=p.read_text(errors='replace').splitlines()
for l in lines:
 if 'Capture cadence' in l or 'frames' in l and 'Debayer' in l or 'dropped' in l.lower():print(l[:240])
