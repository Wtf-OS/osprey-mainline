from pathlib import Path
import subprocess,shutil
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text()
s=s.replace('\tdata->focusWindow_ = {};\n\tdata->focusMode_', '\tconst bool restoreFocus = data->focusState_ == controls::AfStateFocused;\n\tdata->focusWindow_ = {};\n\tdata->focusMode_',1)
s=s.replace('!data->sensor_->focusLens()->setFocusPosition(0)) {\n            data->focusScanPosition_', '!data->sensor_->focusLens()->setFocusPosition(restoreFocus ? data->focusBestPosition_ : 0)) {\n            if (restoreFocus) {\n                data->focusState_ = controls::AfStateFocused;\n                return 0;\n            }\n            data->focusScanPosition_',1)
p.write_text(s)
subprocess.run(['/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin/ninja','-C','/home/debian/osprey-port/libcamera-a16-build-arm','-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run(['/home/debian/osprey-port/mesa-tools/bin/meson','install','-C','/home/debian/osprey-port/libcamera-a16-build-arm','--no-rebuild','--destdir','/home/debian/osprey-port/libcamera-a16-stage'],check=True,stdout=subprocess.DEVNULL)
stage=Path('/home/debian/osprey-port/libcamera-a16-stage/vendor')
win=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/camera-runtime-preview')
pre=Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-camera')
for rel in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/rel,win/rel)
 dest=pre/'ipa_softisp.so.sign' if rel.endswith('.sign') else pre/'prebuilt'/rel
 shutil.copy2(stage/rel,dest)
