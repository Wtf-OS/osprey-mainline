from pathlib import Path
import subprocess
r = Path('/home/debian/osprey-port')
p = r / 'libcamera-osprey/src/android/camera_device.cpp'
s = p.read_text()
old = 'if (settings.getEntry(ANDROID_STATISTICS_FACE_DETECT_MODE, &entry)) {'
assert s.count(old) == 1
s = s.replace(old, '''if (camera_->controls().find(&controls::draft::FaceDetectMode) != camera_->controls().end() &&
        settings.getEntry(ANDROID_STATISTICS_FACE_DETECT_MODE, &entry)) {''')
p.write_text(s)
subprocess.run([str(r / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'), '-C',
                str(r / 'libcamera-a16-build-arm'), '-j4', 'src/android/libcamera-hal.so'], check=True)
subprocess.run([str(r / 'mesa-tools/bin/meson'), 'install', '-C',
                str(r / 'libcamera-a16-build-arm'), '--no-rebuild', '--destdir',
                str(r / 'libcamera-a16-stage')], check=True, stdout=subprocess.DEVNULL)
exec(Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/stage-camera-runtime.py').read_text())
