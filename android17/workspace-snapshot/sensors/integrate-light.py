from pathlib import Path
import shutil
p=Path(__file__).parent
root=Path('/home/debian/osprey-port/lineage')
dest=root/'device/motorola/msm8916-common/mainline-sensors/include/sensors-impl'
shutil.copy2(p/'light.h',dest/'light.h')
f=dest/'Sensors.h';s=f.read_text()
if '#include "light.h"' not in s: s=s.replace('#include "accelerometer.h"','#include "accelerometer.h"\n#include "light.h"')
if 'AddSensor<OspreyLight>();' not in s:s=s.replace('AddSensor<OspreyAccel>();','AddSensor<OspreyAccel>();\n        AddSensor<OspreyLight>();')
f.write_text(s)
shutil.copy2(p/'stml0xx-accel.c',Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/misc/stml0xx-accel.c'))
