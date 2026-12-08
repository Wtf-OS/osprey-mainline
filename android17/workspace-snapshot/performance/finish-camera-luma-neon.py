from pathlib import Path
import subprocess,hashlib,json,shutil,difflib
base=Path('/home/debian/osprey-port');src=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=src/'src/libcamera/software_isp/debayer_cpu.cpp'; production=(perf/'debayer-luma-neon-production.cpp').read_text();assert 'probeStart' not in production and 'smoothLumaRow' in production;p.write_text(production)
p=src/'src/android/jpeg/post_processor_jpeg.cpp';p.write_text((perf/'postprocessor-before-latency-probe.cpp').read_text())
(perf/'camera-luma-neon.patch').write_text(''.join(difflib.unified_diff((perf/'debayer-before-latency-probe.cpp').read_text().splitlines(True),production.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
stage=base/'libcamera-a16-stage/vendor';product=base/'lineage/out/target/product/osprey/system/vendor';rels=['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy'];hashes={}
for r in rels:
 shutil.copy2(stage/r,product/('lib/hw/libcamera-hal.so' if r=='lib/libcamera-hal.so' else r));hashes[r]=hashlib.sha256((stage/r).read_bytes()).hexdigest()
(perf/'camera-luma-neon-runtime-hashes.json').write_text(json.dumps(hashes,indent=2))
