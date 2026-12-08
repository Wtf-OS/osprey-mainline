from pathlib import Path
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
s=p.read_bytes();assert b'colourToNv12Fused(const uint8_t *rgb' in s
(perf/'debayer-colour-fused-candidate.cpp').write_bytes(s)
p.write_bytes((perf/'debayer-before-colour-fused.cpp').read_bytes())
