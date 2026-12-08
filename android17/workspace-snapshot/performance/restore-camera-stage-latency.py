from pathlib import Path
root=Path('/home/debian/osprey-port/libcamera-osprey')
perf=Path(__file__).resolve().parent
for rel in ['src/android/camera_device.cpp','src/libcamera/software_isp/debayer_cpu.cpp','src/android/jpeg/encoder_libjpeg.cpp']:
 p=root/rel;before=(perf/(p.name+'.before-latency-probe')).read_text()
 assert 'OspreyLatency' not in before
 p.write_text(before)
print('Temporary stage logging removed; three files restored exactly.')
