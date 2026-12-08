from pathlib import Path
import json
import shutil

root = Path('/home/debian/osprey-port/lineage')
common = root / 'device/motorola/msm8916-common'
local = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/thermal')
sensors = []
for name, kind, hot in [
    ('cpu0-1-thermal', 'CPU', ['NAN', 'NAN', 75, 85, 'NAN', 'NAN', 97]),
    ('cpu2-3-thermal', 'CPU', ['NAN', 'NAN', 75, 85, 'NAN', 'NAN', 97]),
    ('gpu-thermal', 'GPU', ['NAN', 'NAN', 75, 'NAN', 'NAN', 'NAN', 95]),
    ('max170xx_battery', 'BATTERY', ['NAN', 44, 'NAN', 'NAN', 'NAN', 'NAN', 'NAN']),
    ('modem-thermal', 'UNKNOWN', ['NAN'] * 7),
    ('camera-thermal', 'UNKNOWN', ['NAN'] * 7),
    ('pm8916-thermal', 'UNKNOWN', ['NAN'] * 7),
]:
    sensors.append(dict(Name=name, Type=kind, Multiplier=0.001, HotThreshold=hot,
                        HotHysteresis=[0, 2, 2, 2, 2, 2, 2], Monitor=True,
                        PollingDelay=5000, PassiveDelay=2000, TripPointIgnorable=True))
assert len({s['Name'] for s in sensors}) == len(sensors)
assert all(len(s['HotThreshold']) == 7 for s in sensors)
config = {'Comment': 'Osprey mainline: kernel owns cooling. CPU shutdown from donor thermal-engine.conf; CPU/GPU passive thresholds from mainline DTS. No calibrated skin sensor.',
          'Sensors': sensors, 'CoolingDevices': []}
local.joinpath('thermal-osprey.json').write_text(json.dumps(config, indent=2) + '\n')
common.joinpath('configs/thermal-osprey.json').write_text(local.joinpath('thermal-osprey.json').read_text())
mk = common / 'mainline.mk'
text = mk.read_text()
if 'android.hardware.thermal-service.pixel' not in text:
    text += '''\n# Read mainline thermal zones using the existing configurable Pixel HAL.\nPRODUCT_SOONG_NAMESPACES += hardware/google/pixel/thermal\nPRODUCT_PACKAGES += android.hardware.thermal-service.pixel\nPRODUCT_VENDOR_PROPERTIES += vendor.thermal.config=thermal-osprey.json\nPRODUCT_COPY_FILES += \\\n    device/motorola/msm8916-common/configs/thermal-osprey.json:$(TARGET_COPY_OUT_VENDOR)/etc/thermal-osprey.json\n'''
    mk.write_text(text)
rc = common / 'mainline-boot/init.osprey.rc'
text = rc.read_text()
if 'vendor.thermal.link_ready' not in text:
    text += '\n# Start after the kernel thermal zones and vendor config are available.\non boot\n    setprop vendor.thermal.link_ready 1\n'
    rc.write_text(text)
fc = common / 'sepolicy_tmp/file_contexts'
text = fc.read_text()
if 'android\\.hardware\\.thermal-service\\.pixel' not in text:
    fc.write_text(text + '\n/(vendor|system/vendor)/bin/hw/android\\.hardware\\.thermal-service\\.pixel u:object_r:hal_thermal_default_exec:s0\n')
text = mk.read_text()
if 'PRODUCT_DEXPREOPT_SPEED_APPS += ExactCalculator' not in text:
    mk.write_text(text + '\n# Compile the calculator ahead of time on this low-RAM ARM32 target.\nPRODUCT_DEXPREOPT_SPEED_APPS += ExactCalculator\n')
