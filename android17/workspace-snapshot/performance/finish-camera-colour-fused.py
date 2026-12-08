from pathlib import Path
import subprocess,hashlib,json,shutil,difflib
base=Path('/home/debian/osprey-port');root=base/'libcamera-osprey';perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance');p=root/'src/libcamera/software_isp/debayer_cpu.cpp';s=(perf/'debayer-colour-fused-production.cpp').read_text();assert 'phaseStart' not in s;s=s.replace('\tstatic constexpr int8_t matrix[] = {','\t// shortcut: saturation is uncalibrated; replace after sensor CCM measurements.\n\tstatic constexpr int8_t matrix[] = {',1);p.write_text(s)
(perf/'camera-colour-fused.patch').write_text(''.join(difflib.unified_diff((perf/'debayer-before-phase-profile.cpp').read_text().splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
p=perf/'check-camera-inplace-luma.py';t=p.read_text();a='helper=new[helper_begin:helper_end]';assert t.count(a)==1;t=t.replace(a,a+"\ncolour_begin=new.index('static int colourToNv12(')\ncolour_end=new.index('\\n}\\n',colour_begin)+2\nhelper=new[colour_begin:colour_end]+'\\n'+helper")
t=t.replace('#include <cstdlib>','#include <cstdlib>\n#include <cerrno>').replace('bool chromaDenoise_=chroma, lumaDenoise_=luma;','bool chromaDenoise_=chroma, lumaDenoise_=luma, colourBoost_=false;');p.write_text(t)
subprocess.run(['python3',str(perf/'check-camera-inplace-luma.py')],check=True)
subprocess.run(['python3',str(perf/'check-camera-colour-fused.py')],check=True)
subprocess.run([str(base/'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base/'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
subprocess.run([str(base/'mesa-tools/bin/meson'),'install','-C',str(base/'libcamera-a16-build-arm'),'--no-rebuild','--destdir',str(base/'libcamera-a16-stage')],check=True)
exec((perf/'stage-camera-runtime.py').read_text())
stage=base/'libcamera-a16-stage/vendor';product=base/'lineage/out/target/product/osprey/system/vendor';h={}
for r in ['lib/libcamera.so','lib/libcamera-base.so','lib/libcamera-hal.so','lib/libcamera/ipa/ipa_softisp.so','lib/libcamera/ipa/ipa_softisp.so.sign','bin/libcamera/softisp_ipa_proxy']:
 shutil.copy2(stage/r,product/('lib/hw/libcamera-hal.so' if r=='lib/libcamera-hal.so' else r));h[r]=hashlib.sha256((stage/r).read_bytes()).hexdigest()
(perf/'camera-colour-fused-runtime-hashes.json').write_text(json.dumps(h,indent=2))
