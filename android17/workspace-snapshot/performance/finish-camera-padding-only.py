from pathlib import Path
import subprocess,shutil,json,hashlib,difflib
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=root/'src/libcamera/software_isp/debayer_cpu.cpp';s=(perf/'debayer-padding-production.cpp').read_text();assert 'profileStart' not in s;p.write_text(s)
p=root/'src/android/yuv/post_processor_yuv.cpp';p.write_text((perf/'yuv-before-video-profile.cpp').read_text())
(perf/'camera-nv12-padding-only.patch').write_text(''.join(difflib.unified_diff((perf/'debayer-before-video-profile.cpp').read_text().splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
stage=base/'libcamera-a16-stage/vendor';product=base/'lineage/out/target/product/osprey/system/vendor';h={}
for r in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/r,product/('lib/hw/libcamera-hal.so' if r=='lib/libcamera-hal.so' else r));h[r]=hashlib.sha256((stage/r).read_bytes()).hexdigest()
(perf/'camera-padding-runtime-hashes.json').write_text(json.dumps(h,indent=2))
