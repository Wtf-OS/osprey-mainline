"""Restore the pre-regression boot and panel artifacts without changing TimeKeep."""
from pathlib import Path
import hashlib
import json
import shutil
import struct
import subprocess

port = Path.home() / 'osprey-port'
root = port / 'lineage'
out = port / 'mainline-a16-out'
canonical = root / 'device/motorola/msm8916-common/mainline-boot'
here = Path(__file__).resolve().parent
stage = here / 'backlight-rollback'
stage.mkdir(exist_ok=True)

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

boot = here / 'backlight-rollback-boot.img'
assert sha(boot) == 'e200fb142263705b31e32c42f39020a786528e810028a45657302dfe1fc49d79'
image = out / 'arch/arm64/boot/Image.gz'
data = boot.read_bytes()
offset = 512 * 1024
assert data[offset:offset + 8] == b'ANDROID!'
size = struct.unpack_from('<I', data, offset + 8)[0]
payload = data[offset + 2048:offset + 2048 + size]
assert payload.startswith(image.read_bytes())
old_dtb = payload[len(image.read_bytes()):]
assert old_dtb[:4] == bytes.fromhex('d00dfeed')
dtb = out / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dtb'
assert dtb.read_bytes() == old_dtb, 'Restored source DTB differs from the previous boot'
module = out / 'drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.ko'
assert b'7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty' in module.read_bytes()
assert b'led_backlight' not in (port / 'linux-mainline-osprey/drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.c').read_bytes()
strip = root / 'prebuilts/clang/host/linux-x86/clang-r563880c/bin/llvm-strip'
subprocess.run([str(strip), '--strip-debug', '-o', str(stage / module.name), str(module)], check=True)
shutil.copy2(canonical / 'osprey-hardware.sh', stage / 'osprey-hardware.sh')
shutil.copy2(boot, stage / 'boot.img')
assert b'load bd65b60' not in (stage / 'osprey-hardware.sh').read_bytes()
shutil.copy2(boot, canonical / 'boot-mainline.img')
shutil.copy2(module, canonical / 'modules' / module.name)
shutil.copy2(stage / module.name, root / 'out/target/product/osprey/system/vendor/lib/modules' / module.name)
shutil.copy2(stage / 'osprey-hardware.sh', root / 'out/target/product/osprey/system/vendor/bin/osprey-hardware.sh')
metadata = canonical / 'kernel-artifacts.json'
fix = json.loads(metadata.read_text())
fix.update(boot_sha256=sha(boot), dtb_sha256=sha(dtb))
fix['modules'][module.name] = sha(module)
fix['modules'].pop('bd65b60.ko', None)
metadata.write_text(json.dumps(fix, indent=2) + '\n')
(stage / 'manifest.json').write_text(json.dumps({p.name: sha(p) for p in stage.iterdir() if p.name != 'manifest.json'}, indent=2) + '\n')
print((stage / 'manifest.json').read_text())
