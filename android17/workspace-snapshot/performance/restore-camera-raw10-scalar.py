from pathlib import Path
import subprocess,shutil,json,hashlib,difflib
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');paths=['debayer_cpu.cpp','debayer_cpu.h'];patch=''
for name in paths:
 p=root/'src/libcamera/software_isp'/name;old=(perf/('debayer-before-raw10-neon.'+name.split('.')[-1])).read_text();candidate=p.read_text();patch+=''.join(difflib.unified_diff(old.splitlines(True),candidate.splitlines(True),fromfile='a/src/libcamera/software_isp/'+name,tofile='b/src/libcamera/software_isp/'+name));p.write_text(old)
(perf/'camera-raw10-neon-rejected.patch').write_text(patch)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
stage=base/'libcamera-a16-stage/vendor';product=base/'lineage/out/target/product/osprey/system/vendor';h={}
for r in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/r,product/('lib/hw/libcamera-hal.so' if r=='lib/libcamera-hal.so' else r));h[r]=hashlib.sha256((stage/r).read_bytes()).hexdigest()
(perf/'camera-raw10-restored-runtime-hashes.json').write_text(json.dumps(h,indent=2))
