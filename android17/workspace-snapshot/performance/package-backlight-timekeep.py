"""Stage matched backlight modules, DTB boot and upstream TimeKeep artifacts."""
from pathlib import Path
import hashlib
import json
import shutil
import struct
import subprocess
import sys

port = Path.home() / 'osprey-port'
root = port / 'lineage'
out = port / 'mainline-a16-out'
canonical = root / 'device/motorola/msm8916-common/mainline-boot'
product = root / 'out/target/product/osprey'
stage_name = sys.argv[1] if len(sys.argv) == 2 else 'backlight-timekeep'
assert stage_name in ('backlight-timekeep', 'backlight-sequenced')
stage = Path(__file__).resolve().parent / stage_name
assert not (stage / 'REJECTED.txt').exists(), 'Historical backlight build rejected; do not recreate it'
stage.mkdir(exist_ok=True)
fix = json.loads((canonical / 'kernel-artifacts.json').read_text())

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

image = out / 'arch/arm64/boot/Image.gz'
assert sha(image) == fix['kernel_sha256'], 'Keep the current kernel binary and ABI'
original = canonical / 'boot-mainline.img'
assert sha(original) == fix['boot_sha256']
data = original.read_bytes()
offset = 512 * 1024
assert data[offset:offset+8] == b'ANDROID!'
dtb = out / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dtb'
assert subprocess.check_output(['fdtget', str(dtb), '/soc@0/i2c@78b5000/backlight@64', 'compatible'], text=True).strip() == 'rohm,bd65b60'
payload = stage / 'Image.gz-dtb'
payload.write_bytes(image.read_bytes() + dtb.read_bytes())
inner = stage / 'inner-boot.img'
subprocess.run(['python3', str(root / 'system/tools/mkbootimg/mkbootimg.py'),
    '--kernel', str(payload), '--header_version', '0', '--base', '0x80000000',
    '--kernel_offset', '0x80000', '--tags_offset', '0x1e00000', '--pagesize', '2048',
    '--cmdline', fix['cmdline'], '-o', str(inner)], check=True)
new = data[:offset] + inner.read_bytes()
assert len(new) <= len(data)
boot = stage / 'boot.img'
boot.write_bytes(new + bytes(len(data) - len(new)))
assert struct.unpack_from('<I', boot.read_bytes(), offset+16)[0] == 0

files = {}
strip = root / 'prebuilts/clang/host/linux-x86/clang-r563880c/bin/llvm-strip'
for relative in (
    'drivers/video/backlight/bd65b60.ko',
    'drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.ko',
    'drivers/power/supply/fan54046-monitor.ko',
):
    source = out / relative
    assert b'vermagic=' + fix['kernel_release'].encode() + b' ' in source.read_bytes()
    destination = stage / 'vendor/lib/modules' / source.name
    destination.parent.mkdir(parents=True, exist_ok=True)
    subprocess.run([str(strip), '--strip-debug', '-o', str(destination), str(source)], check=True)
    files['/' + destination.relative_to(stage).as_posix()] = sha(destination)

source = canonical / 'osprey-hardware.sh'
destination = stage / 'vendor/bin/osprey-hardware.sh'
destination.parent.mkdir(parents=True, exist_ok=True)
shutil.copy2(source, destination)
files['/vendor/bin/osprey-hardware.sh'] = sha(destination)

if stage_name == 'backlight-sequenced':
    probe = (port / 'linux-mainline-osprey/drivers/video/backlight/bd65b60.c').read_text().split('static int bd65b60_probe', 1)[1].split('static void bd65b60_shutdown', 1)[0]
    assert all(call not in probe for call in ('regmap_write(', 'regmap_update_bits(', 'backlight_update_status('))
    source = canonical / 'init.osprey.rc'
    text = source.read_text()
    assert text.index('bd65b60.ko') < text.index('panel-motorola-osprey-inx.ko') < text.index('simple-framebuffer/unbind')
    shutil.copy2(source, stage / 'init.osprey.rc')
    files['/init.osprey.rc'] = sha(stage / 'init.osprey.rc')

manifest = dict(boot_sha256=sha(boot), kernel_sha256=sha(image), dtb_sha256=sha(dtb),
                previous_canonical_boot_sha256=fix['boot_sha256'],
                previous_installed_boot_sha256='e200fb142263705b31e32c42f39020a786528e810028a45657302dfe1fc49d79',
                kernel_release=fix['kernel_release'], files=files)
(stage / 'backlight-only.json').write_text(json.dumps(manifest, indent=2) + '\n')

for relative in (
    'bin/timekeep', 'app/TimeKeep/TimeKeep.apk', 'etc/init/timekeep.rc',
    'etc/selinux/precompiled_sepolicy', 'etc/selinux/vendor_sepolicy.cil',
    'etc/selinux/vendor_file_contexts', 'etc/selinux/vendor_property_contexts',
    'etc/selinux/vendor_seapp_contexts',
    'etc/selinux/precompiled_sepolicy.plat_sepolicy_and_mapping.sha256',
    'etc/selinux/precompiled_sepolicy.system_ext_sepolicy_and_mapping.sha256',
    'etc/selinux/precompiled_sepolicy.product_sepolicy_and_mapping.sha256',
):
    source = product / 'system/vendor' / relative
    assert source.is_file(), source
    destination = stage / 'vendor' / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    files['/' + destination.relative_to(stage).as_posix()] = sha(destination)

assert b'vendor_timekeep' in (stage / 'vendor/etc/selinux/vendor_sepolicy.cil').read_bytes()
assert b'load bd65b60' in (stage / 'vendor/bin/osprey-hardware.sh').read_bytes()
(stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
