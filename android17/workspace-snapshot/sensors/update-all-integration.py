from pathlib import Path
p=Path(__file__).parent
f=p/'integrate.py';s=f.read_text().replace("('light.h', 'proximity.h')", "('light.h', 'proximity.h', 'magnetometer.h')")
s=s.replace('#include "proximity.h"\'', '#include "proximity.h"\\n#include "magnetometer.h"\'')
s=s.replace('AddSensor<OspreyProximity>();\'', 'AddSensor<OspreyProximity>();\\n        if (OspreyMag::available()) AddSensor<OspreyMag>();\'')
f.write_text(s)
f=Path('/home/debian/osprey-port/linux-mainline-osprey/arch/arm64/configs/osprey-sensors.config')
f.write_text('CONFIG_STML0XX_ACCEL=m\nCONFIG_AK8975=m\nCONFIG_SUSPEND=y\nCONFIG_PM_DEBUG=y\nCONFIG_PM_SLEEP_DEBUG=y\n')
