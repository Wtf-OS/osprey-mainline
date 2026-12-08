from pathlib import Path
import subprocess, shutil

r = Path('/home/debian/osprey-port/lineage')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p = r / 'frameworks/av/media/codec2/components/avc/C2SoftAvcEnc.h'
s = p.read_text()
old = '#define DEFAULT_ENC_SPEED           IVE_NORMAL'
assert s.count(old) == 1 or '#define DEFAULT_ENC_SPEED           IVE_FASTEST' in s
p.write_text(s.replace(old, '#define DEFAULT_ENC_SPEED           IVE_FASTEST'))
base = 'out/soong/.intermediates/frameworks/av/media/codec2/components/avc/libcodec2_soft_avcenc/android_arm_armv8-a_cortex-a53_shared_cfi_apex31/'
target = base + 'libcodec2_soft_avcenc.so'
commands = subprocess.check_output([
    'prebuilts/build-tools/linux-x86/bin/ninja', '-f', 'out/combined-lineage_osprey.ninja',
    '-t', 'commands', target], cwd=r, text=True).splitlines()
selected = [c for c in commands if ('C2SoftAvcEnc.cpp' in c and ' -c ' in c)] + commands[-3:]
assert len(selected) == 4, len(selected)
(w / 'camera-fast-avc-commands.txt').write_text('\n'.join(selected))
for c in selected:
    subprocess.run(c, cwd=r, shell=True, executable='/bin/bash', check=True)
shutil.copy2(r / target, w / 'libcodec2_soft_avcenc-fast.so')
(w / 'camera-fast-avc.patch').write_bytes(subprocess.check_output(
    ['git', 'diff', '--', 'media/codec2/components/avc/C2SoftAvcEnc.h'], cwd=r / 'frameworks/av'))
