from pathlib import Path
import subprocess,shutil,hashlib,json
base=Path('/home/debian/osprey-port');perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=base/'libcamera-osprey/src/android/camera_device.cpp';p.write_text((perf/'camera-device-before-video-three.cpp').read_text())
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
stage=base/'libcamera-a16-stage/vendor';product=base/'lineage/out/target/product/osprey/system/vendor';hashes={}
for r in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/r,product/('lib/hw/libcamera-hal.so' if r=='lib/libcamera-hal.so' else r));hashes[r]=hashlib.sha256((stage/r).read_bytes()).hexdigest()
(perf/'camera-fps-controls-runtime-hashes.json').write_text(json.dumps(hashes,indent=2))
