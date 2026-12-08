from pathlib import Path
p=Path(__file__).parent
f=p/'integrate.py';s=f.read_text()
s=s.replace("header = header.replace('#include \"Sensor.h\"', '#include \"Sensor.h\"\\n#include \"accelerometer.h\"')", "header = header.replace('#include \"Sensor.h\"', '#include \"Sensor.h\"\\n#include \"accelerometer.h\"\\n#include \"light.h\"\\n#include \"proximity.h\"')")
s=s.replace("'        AddSensor<OspreyAccel>();'", "'        AddSensor<OspreyAccel>();\\n        AddSensor<OspreyLight>();\\n        AddSensor<OspreyProximity>();'")
s=s.replace("header = (example /", "for name in ('light.h', 'proximity.h'):\n    shutil.copy2(Path(__file__).parent / name, dest / 'include/sensors-impl' / name)\nheader = (example /",1)
f.write_text(s)
f=p/'prepare-install.py';s=f.read_text().replace('osprey-a17-navigation-sensors-v1.zip','osprey-a17-navigation-sensors-v2.zip')
s=s.replace("    'system/vendor/lib/modules/stml0xx-accel.ko':", "    'system/vendor/etc/permissions/android.hardware.sensor.light.xml': tree/'frameworks/native/data/etc/android.hardware.sensor.light.xml',\n    'system/vendor/etc/permissions/android.hardware.sensor.proximity.xml': tree/'frameworks/native/data/etc/android.hardware.sensor.proximity.xml',\n    'system/vendor/lib/modules/stml0xx-accel.ko':")
f.write_text(s)
