from pathlib import Path
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
assert p.read_bytes()==(perf/'debayer-before-packed-store.cpp').read_bytes()
p.write_bytes((perf/'debayer-packed-store-candidate.cpp').read_bytes())
