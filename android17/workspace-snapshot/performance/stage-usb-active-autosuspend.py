"""Package the rebuilt USB kernel while preserving the verified boot chain."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess

port = Path.home() / 'osprey-port'
common = port / 'lineage/device/motorola/msm8916-common/mainline-boot'
here = Path(__file__).resolve().parent
stage = here / 'usb-active-autosuspend'
stage.mkdir(exist_ok=True)
metadata = common / 'kernel-artifacts.json'
before = json.loads(metadata.read_text())
assert before['boot_sha256'] == '957e17d806bff9b730c011c92bd840bb816d8b1d3cd079fda62c65874f578748'
(stage / 'previous-kernel-artifacts.json').write_text(json.dumps(before, indent=2) + '\n')
subprocess.run(['python3', str(here.parent / 'prepare-kernel.py')], check=True)
after = json.loads(metadata.read_text())
for key in ('kernel_release', 'dtb_sha256', 'lk2nd_sha256', 'cmdline'):
    assert after[key] == before[key], key
assert after['kernel_sha256'] != before['kernel_sha256']
changed = {name for name, digest in after['modules'].items() if before['modules'].get(name) != digest}
assert not changed, 'Review unexpected module changes before installation: ' + repr(changed)
shutil.copy2(common / 'boot-mainline.img', stage / 'boot.img')
assert hashlib.sha256((stage / 'boot.img').read_bytes()).hexdigest() == after['boot_sha256']
manifest = {
    'previous_boot_sha256': before['boot_sha256'],
    'boot_sha256': after['boot_sha256'],
    'kernel_sha256': after['kernel_sha256'],
    'kernel_release': after['kernel_release'],
    'changed_modules': sorted(changed),
    'unchanged': ['DTB', 'lk2nd', 'cmdline', 'all installed modules', 'panel', 'TimeKeep'],
}
(stage / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
