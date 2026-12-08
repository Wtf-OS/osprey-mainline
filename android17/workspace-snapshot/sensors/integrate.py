from pathlib import Path
import shutil

root = Path('/home/debian/osprey-port/lineage')
example = root / 'hardware/interfaces/sensors/aidl/default'
common = root / 'device/motorola/msm8916-common'
dest = common / 'mainline-sensors'
(dest / 'include/sensors-impl').mkdir(parents=True, exist_ok=True)
(dest / 'include/sensors-impl/Sensor.h').write_text('#pragma once\n' + (example / 'include/sensors-impl/Sensor.h').read_text())
shutil.copy2(Path(__file__).parent / 'accelerometer.h', dest / 'include/sensors-impl/accelerometer.h')
for name in ('light.h', 'proximity.h', 'magnetometer.h'):
    shutil.copy2(Path(__file__).parent / name, dest / 'include/sensors-impl' / name)
header = (example / 'include/sensors-impl/Sensors.h').read_text()
header = header.replace('#include "Sensor.h"', '#include "Sensor.h"\n#include "accelerometer.h"\n#include "light.h"\n#include "proximity.h"\n#include "magnetometer.h"')
start = header.index('        AddSensor<AccelSensor>();')
end = header.index('\n    }', start)
header = header[:start] + '        AddSensor<OspreyAccel>();\n        AddSensor<OspreyLight>();\n        AddSensor<OspreyProximity>();\n        if (OspreyMag::available()) AddSensor<OspreyMag>();' + header[end:]
header = header.replace('        if (mEventQueue == nullptr)', '        if (events.empty() || mEventQueue == nullptr)')
header = header.replace('        mWakeLockThread.join();', '        if (mWakeLockThread.joinable()) mWakeLockThread.join();')
(dest / 'include/sensors-impl/Sensors.h').write_text(header)
shutil.copy2(example / 'main.cpp', dest / 'main.cpp')
filegroup = '''
// Reuse the AOSP FMQ and scheduling implementation with device-specific sensors.
filegroup {
    name: "sensors_aidl_default_sources",
    srcs: ["Sensors.cpp", "Sensor.cpp"],
    visibility: ["//device/motorola/msm8916-common:__subpackages__"],
}
'''
bp = example / 'Android.bp'
if 'name: "sensors_aidl_default_sources"' not in bp.read_text():
    bp.write_text(bp.read_text() + filegroup)
(dest / 'Android.bp').write_text('''cc_binary {
    name: "android.hardware.sensors-service.osprey",
    vendor: true,
    relative_install_path: "hw",
    srcs: ["main.cpp", ":sensors_aidl_default_sources"],
    local_include_dirs: ["include"],
    shared_libs: ["libbinder_ndk", "liblog"],
    static_libs: ["android.hardware.common-V2-ndk", "android.hardware.common.fmq-V1-ndk",
        "android.hardware.sensors-V3-ndk", "android.system.suspend-V1-ndk",
        "libbase", "libcutils", "libfmq", "libpower", "libutils"],
    init_rc: ["sensors-osprey.rc"],
    vintf_fragments: ["sensors-osprey.xml"],
}
''')
(dest / 'sensors-osprey.rc').write_text('''service vendor.osprey-sensors /vendor/bin/hw/android.hardware.sensors-service.osprey
    class hal
    user system
    group system
    rlimit rtprio 10 10
    seclabel u:r:init:s0
''')
(dest / 'sensors-osprey.xml').write_text('''<manifest version="1.0" type="device">
    <hal format="aidl"><name>android.hardware.sensors</name><version>3</version>
        <fqname>ISensors/default</fqname></hal>
</manifest>
''')
bp = common / 'Android.bp'
text = bp.read_text()
if '"mainline-sensors"' not in text:
    text = text.replace('"mainline-modem"', '"mainline-modem", "mainline-sensors"')
    bp.write_text(text)
mk = common / 'mainline.mk'
line = '\nPRODUCT_PACKAGES += android.hardware.sensors-service.osprey\n'
if line not in mk.read_text():
    mk.write_text(mk.read_text() + line)
print(dest)
