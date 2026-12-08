from pathlib import Path
import subprocess
perf=Path(__file__).resolve().parent
source=Path('/home/debian/osprey-port/libcamera-osprey/src/android/camera_device.cpp').read_text()
a=source.index('    if (camera_->controls().count(&controls::FrameDurationLimits)');b=source.index('    if (camera_->controls().count(&controls::draft::OspreyFlashMode)',a)
block=source[a:b]
p=perf/'check-camera-fps-controls.cpp';s=p.read_text();a=s.index('    if (camera_->controls().count(&controls::FrameDurationLimits)');b=s.index('return 0;}',a);s=s[:a]+block+s[b:];p.write_text(s)
subprocess.run(['/usr/bin/c++','-std=c++20','-O2','-Wall','-Wextra','-Werror','-fsanitize=address,undefined',str(p),'-o','/tmp/check-camera-fps-controls'],check=True)
subprocess.run(['/tmp/check-camera-fps-controls'],check=True)
print('Current production FPS conversion checks passed')
