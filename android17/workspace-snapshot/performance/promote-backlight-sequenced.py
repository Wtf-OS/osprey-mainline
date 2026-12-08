"""Keep future ROM builds aligned with the installed, booted backlight fix."""
from pathlib import Path
import hashlib
import json
import shutil

port = Path.home() / 'osprey-port'
stage = Path(__file__).resolve().parent / 'backlight-sequenced'
root = port / 'lineage'
canonical = root / 'device/motorola/msm8916-common/mainline-boot'
product = root / 'out/target/product/osprey'
fix = json.loads((stage / 'backlight-only.json').read_text())
receipt = json.loads((stage / 'installed-backlight-only.json').read_text())
assert receipt['readback_verified'] and receipt['files'] == fix['files']

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert sha(stage / 'boot.img') == receipt['boot_sha256']
for remote, digest in receipt['files'].items():
    source = stage / remote.lstrip('/')
    assert sha(source) == digest
    destination = product / ('root/init.osprey.rc' if remote == '/init.osprey.rc' else 'system' + remote)
    assert destination.parent.is_dir(), destination
    shutil.copy2(source, destination)
shutil.copy2(stage / 'boot.img', canonical / 'boot-mainline.img')
metadata = canonical / 'kernel-artifacts.json'
data = json.loads(metadata.read_text())
for key in ('boot_sha256', 'dtb_sha256'):
    data[key] = fix[key]
for relative in ('drivers/video/backlight/bd65b60.ko',
                 'drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.ko',
                 'drivers/power/supply/fan54046-monitor.ko'):
    source = port / 'mainline-a16-out' / relative
    shutil.copy2(source, canonical / 'modules' / source.name)
    data['modules'][source.name] = sha(source)
metadata.write_text(json.dumps(data, indent=2) + '\n')
print('Canonical boot, modules, init and product output match the installed fix.')
