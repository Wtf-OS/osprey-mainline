from pathlib import Path
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
(perf/'debayer-packed-store-candidate.cpp').write_bytes(p.read_bytes())
p.write_bytes((perf/'debayer-before-packed-store.cpp').read_bytes())
print('Restored pre-candidate source for matched control; candidate preserved.')
