from pathlib import Path
p=Path(__file__).parent
s=(p/'light.h').read_text()
s=s.replace('OspreyLight','OspreyProximity').replace('LightSensor','ProximitySensor').replace('Osprey ambient light','Osprey proximity').replace('android.sensor.light','android.sensor.proximity').replace('mSensorInfo.maxRange = 27000','mSensorInfo.maxRange = 100').replace('mSensorInfo.power = 0.175f','mSensorInfo.power = 3.0f').replace('/light_lux','/proximity').replace('lux > 65535','lux > 2').replace('SensorType::LIGHT','SensorType::PROXIMITY').replace('static_cast<float>(lux)','lux == 0 ? 100.0f : lux == 1 ? 3.0f : 1.0f')
s=s.replace('        mSensorInfo.flags =', '        // shortcut: awake polling; add wake-up capability after hub IRQ suspend support.\n        mSensorInfo.flags =')
(p/'proximity.h').write_text(s)
root=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-sensors/include/sensors-impl')
(root/'proximity.h').write_text(s)
f=root/'Sensors.h';s=f.read_text();s=s.replace('#include "light.h"','#include "light.h"\n#include "proximity.h"');s=s.replace('AddSensor<OspreyLight>();','AddSensor<OspreyLight>();\n        AddSensor<OspreyProximity>();');f.write_text(s)
