# Osprey remaining sensors audit

Compared the running Android 17 sensorservice with the preserved osprey device tree, STML0XX HAL and mainline source. Only the accelerometer currently supplies Android events.

| Function | Donor evidence | Current mainline state | Required work |
| --- | --- | --- | --- |
| Accelerometer | Kionix entry in STML0XX/SensorList.h | Live three-axis samples, registered with Android | Improve rate and power management later |
| Ambient light | TAOS entry; osprey-specific CT406 ALS calibration in msm8916-osprey.dtsi | Not exposed by current driver or HAL | Preserve donor calibration, read hub ALS, add on-change HAL sensor and automatic-brightness configuration |
| Proximity | TAOS entry; osprey-specific CT406 thresholds; donor logs report covered/uncovered | Not exposed by current driver or HAL | Configure hub, expose proximity, implement wake-up interrupt and event handling |
| Magnetic field | Osprey enables _ENABLE_MAGNETOMETER; AK09912 at I2C 0x0c, reset GPIO90, IRQ GPIO50, layout5; donor akmd09912 running | Mainline DTS has only magnetometer comment; CONFIG_AK8975=m supports AK09912 but module is absent on phone | Add DT node, supplies/orientation, install driver and provide calibrated HAL events |
| Orientation | Donor AKM derived sensor | Not exposed | Derive from working accelerometer and calibrated compass |
| Motorola gestures | Display rotate, flat, stowed, camera activation, glance; chopchop enabled for osprey | Not exposed | Port hub event handling and Android consumers after basic sensors |
| Gyroscope / pressure | No corresponding entries in osprey donor SensorList.h | Not exposed | Do not advertise on the basis of generic hub register definitions |

Rotation vector is explicitly commented out in the donor list. Secondary accelerometer is exposed only in donor eng builds; this alone does not prove a second physical chip. IIO device0 on the current phone is the PMIC ADC, not a compass.

PackageManager currently advertises compass although sensorservice has no magnetic sensor. Feature declarations must be reconciled with functional HAL sensors when packaging the next update.

This audit did not enable additional sensors, probe the compass bus or measure ALS/proximity. Prioritize ambient light and proximity using the already working hub, then AK09912 using the existing mainline driver. No firmware flash is required by the proposed first steps.
