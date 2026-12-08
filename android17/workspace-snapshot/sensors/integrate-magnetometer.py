from pathlib import Path
import shutil
p=Path(__file__).parent
root=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-sensors/include/sensors-impl')
shutil.copy2(p/'magnetometer.h',root/'magnetometer.h')
f=root/'Sensors.h';s=f.read_text();s=s.replace('#include "proximity.h"','#include "proximity.h"\n#include "magnetometer.h"');s=s.replace('AddSensor<OspreyProximity>();','AddSensor<OspreyProximity>();\n        if (OspreyMag::available()) AddSensor<OspreyMag>();');f.write_text(s)
