from pathlib import Path
import json,hashlib,shutil
p=Path(__file__).parent
f=p/'manifest.json';r=json.loads(f.read_text())
if not (p/'manifest-v1.json').exists():shutil.copy2(f,p/'manifest-v1.json')
r['module_sha256']=hashlib.sha256((p/'stml0xx-accel.ko').read_bytes()).hexdigest()
r['sensors']=['accelerometer','light','proximity (wake-up)']
f.write_text(json.dumps(r,indent=2)+'\n')
root=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common')
shutil.copy2(p/'stml0xx-accel.ko',root/'mainline-boot/modules/stml0xx-accel.ko')
shutil.copy2(p/'stml0xx-accel.c',Path('/home/debian/osprey-port/linux-mainline-osprey/drivers/misc/stml0xx-accel.c'))
f=root/'mainline.mk';s=f.read_text()
for name in ('light','proximity'):
    line=f'PRODUCT_COPY_FILES += frameworks/native/data/etc/android.hardware.sensor.{name}.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.sensor.{name}.xml\n'
    if line not in s:s+='\n'+line
f.write_text(s)
