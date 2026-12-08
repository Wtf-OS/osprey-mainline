from pathlib import Path
import shutil, json, hashlib, subprocess

r = Path('/home/debian/osprey-port/lineage')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
c = r / 'device/motorola/msm8916-common/mainline-boot'
script = c / 'osprey-hardware.sh'
s = script.read_text()
marker = '\n# Hardware AVC encoder; camera/USB remain usable if probing fails.\n'
assert marker in s
script.write_text(s[:s.index(marker)])
init = c / 'init.osprey.rc'
s = init.read_text()
marker = '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod /vendor/lib/modules/stml0xx-accel.ko\n'
assert marker in s
if '/vendor/lib/modules/venus-core.ko' not in s:
    loads = ''.join('    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod /vendor/lib/modules/' + m + '.ko\n'
                    for m in ['videobuf2-dma-contig', 'v4l2-mem2mem', 'venus-core', 'venus-enc'])
    init.write_text(s.replace(marker, marker + loads, 1))
shutil.copy2(init, w / 'init-venus.osprey.rc')
manifest = c / 'kernel-artifacts.json'
data = json.loads(manifest.read_text())
for p in (c / 'modules').glob('*.ko'):
    data['modules'][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
manifest.write_text(json.dumps(data, indent=2) + '\n')
clang = '/home/debian/osprey-port/android-ndk-r27d/toolchains/llvm/prebuilt/linux-x86_64/bin/armv7a-linux-androideabi21-clang'
subprocess.run([clang, '-O2', '-Wall', '-Wextra', '-Werror', str(w / 'probe-venus-v4l2.c'), '-o', str(w / 'probe-venus-v4l2')], check=True)
print('Actual init action updated; Venus query probe built.')
