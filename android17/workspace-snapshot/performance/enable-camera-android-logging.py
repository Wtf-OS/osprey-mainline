from pathlib import Path
import subprocess
r = Path('/home/debian/osprey-port')
p = r / 'libcamera-osprey/src/android/camera_hal_manager.cpp'
s = p.read_text()
assert '#include <libcamera/logging.h>' not in s
s = s.replace('#include <libcamera/camera.h>', '#include <libcamera/camera.h>\n#include <libcamera/logging.h>')
s = s.replace('int CameraHalManager::init()\n{', '''int CameraHalManager::init()
{
#ifdef __ANDROID__
    // Android syslog reaches logcat; provider stderr is discarded.
    logSetTarget(LoggingTargetSyslog);
#endif''')
p.write_text(s)
subprocess.run([str(r / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'), '-C',
                str(r / 'libcamera-a16-build-arm'), '-j4', 'src/android/libcamera-hal.so'], check=True)
subprocess.run([str(r / 'mesa-tools/bin/meson'), 'install', '-C',
                str(r / 'libcamera-a16-build-arm'), '--no-rebuild', '--destdir',
                str(r / 'libcamera-a16-stage')], check=True, stdout=subprocess.DEVNULL)
exec(Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/stage-camera-runtime.py').read_text())
