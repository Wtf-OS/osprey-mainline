from pathlib import Path
p=Path('/home/debian/osprey-port/libcamera-osprey/include/libcamera/internal/software_isp/benchmark.h');print(p.read_text())
p=Path('/home/debian/osprey-port/libcamera-osprey/src/android/yuv/post_processor_yuv.cpp');print(p.read_text()[2000:13000])
