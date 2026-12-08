from pathlib import Path
import shutil, hashlib

r = Path('/home/debian/osprey-port/lineage')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
c = r / 'device/motorola/msm8916-common/mainline-boot'
stage = w / 'venus-kernel-stage'
stage.mkdir(exist_ok=True)
for name in ['videobuf2-dma-contig', 'v4l2-mem2mem', 'venus-core', 'venus-enc']:
    shutil.copy2(c / 'modules' / (name + '.ko'), stage / (name + '.ko'))
shutil.copy2(c / 'firmware/qcom/venus-1.8/venus.mbn', stage / 'venus.mbn')
shutil.copy2(c / 'osprey-hardware.sh', stage / 'osprey-hardware.sh')
shutil.copy2(w / 'boot-venus.img', stage / 'boot.img')
assert hashlib.sha256((stage / 'boot.img').read_bytes()).hexdigest() == 'bc3420d84aacb2152003e4145fdf41cf9659e37325d6688f312debb30c19fffb'
fc = c / 'sepolicy/file_contexts'
s = fc.read_text()
line = r'/(vendor|system/vendor)/bin/hw/android\.hardware\.media\.c2-service-v4l2 u:object_r:mediacodec_exec:s0'
if line not in s:
    fc.write_text(s + '\n' + line + '\n')
print('Venus kernel probe staged; no Codec2 service installed yet.')
