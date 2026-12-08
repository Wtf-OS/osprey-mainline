from pathlib import Path
import shutil
stage=Path('/home/debian/osprey-port/libcamera-a16-stage/vendor')
win=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/camera-runtime-preview')
pre=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-camera')
for rel in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/rel,win/rel)
 shutil.copy2(stage/rel,pre/('ipa_softisp.so.sign' if rel.endswith('.sign') else 'prebuilt/'+Path(rel).name))
