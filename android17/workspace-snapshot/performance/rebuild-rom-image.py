"""Repack the staged Android 17 product without recompiling unchanged platform code."""
from pathlib import Path
import hashlib
import json
import os
import re
import shutil
import subprocess

root = Path.home()/'osprey-port/lineage'
product = root/'out/target/product/osprey'
common = root/'device/motorola/msm8916-common'
perf = Path(__file__).resolve().parent

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

assert shutil.disk_usage(root).free > 7*1024**3, 'Need 7 GiB for image creation and packaging'
audit = json.loads((perf/'rom-image-input-audit.json').read_text())
assert audit['outside_graph'] == [
    'product/app/Camera2/lib/arm/libjni_jpegutil.so',
    'product/app/Camera2/lib/arm/libjni_tinyplanet.so']
# The scoped APK embeds both JNI libraries; obsolete external links stay excluded.
for name in ('osprey-modem.sh', 'osprey-rmtfs'):
    target = product/'system/vendor/bin'/name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(common/'mainline-modem'/name, target)
    target.chmod(0o755)
commands = (perf/'rom-missing-copy-commands.txt').read_text().splitlines()
assert len(commands) == len(audit['missing_product'])
for relative, command in zip(audit['missing_product'], commands):
    if relative in ('vendor/bin/osprey-modem.sh', 'vendor/bin/osprey-rmtfs'):
        continue
    subprocess.run(command, shell=True, executable='/bin/bash', cwd=root, check=True)

# Refresh source-owned startup/config files that were previously installed live.
copies = {
    'root/init.osprey.rc': 'mainline-boot/init.osprey.rc',
    'system/vendor/bin/osprey-hardware.sh': 'mainline-boot/osprey-hardware.sh',
    'system/vendor/etc/fstab.osprey': 'mainline-boot/fstab.osprey',
    'system/vendor/etc/ueventd.rc': 'mainline-boot/ueventd.osprey.rc',
    'system/vendor/etc/init/osprey-modem.rc': 'mainline-modem/osprey-modem.rc',
    'system/vendor/etc/init/radio.rc': 'mainline-modem/radio/radio.rc',
    'system/vendor/etc/init/sensors-osprey.rc': 'mainline-sensors/sensors-osprey.rc',
    'system/vendor/etc/libcamera/configuration.yaml': 'mainline-camera/configuration.yaml',
    'system/vendor/etc/libcamera/camera_hal.yaml': 'mainline-camera/camera_hal.yaml',
    'system/vendor/share/libcamera/ipa/softisp/s5k3m2.yaml': 'mainline-camera/s5k3m2.yaml',
    'system/vendor/share/libcamera/ipa/softisp/uncalibrated.yaml': 'mainline-camera/uncalibrated.yaml',
    'system/vendor/etc/media_profiles_V1_0.xml': 'mainline-camera/media_profiles_V1_0.xml',
}
for target, source in copies.items():
    shutil.copy2(common/source, product/target)

lines = (root/'out/build-lineage_osprey.ninja').read_text().splitlines()
prefix = 'out/target/product/osprey/obj/PACKAGING/system_intermediates/file_list.txt'
rule = [s for s in lines if s.startswith(' rspfile_content = ') and prefix in s]
assert len(rule) == 1
paths = set(re.findall(r'echo "([^"]+)" >> '+re.escape(prefix), rule[0]))
assert len(paths) == audit['graph_files']
paths.update('vendor/lib/'+name+'.so' for name in ('pixel-power-ext-V1-ndk', 'pixelatoms-cpp'))
paths.update('vendor/lib/modules/'+name for name in json.loads(
    (common/'mainline-boot/kernel-artifacts.json').read_text())['modules'])
paths.update(('vendor/bin/timekeep', 'vendor/app/TimeKeep/TimeKeep.apk',
              'vendor/etc/init/timekeep.rc'))
assert all((product/'system'/p).exists() or (product/'system'/p).is_symlink() for p in paths)
image_dir = product/'obj/PACKAGING/system_intermediates'
file_list = image_dir/'file_list.current.txt'
file_list.write_text(''.join(p+'\n' for p in sorted(paths)))
print('Validated image entries:', len(paths), flush=True)

# Use current installed policy contexts, including the new RAW64/JPEG64 helpers.
contexts = [product/'system'/p for p in (
    'etc/selinux/plat_file_contexts', 'system_ext/etc/selinux/system_ext_file_contexts',
    'product/etc/selinux/product_file_contexts', 'vendor/etc/selinux/vendor_file_contexts',
    'vendor/odm/etc/selinux/odm_file_contexts')]
context_text = image_dir/'file_contexts.current'
context_text.write_bytes(b'\n'.join(p.read_bytes() for p in contexts)+b'\n')
compiled = image_dir/'file_contexts.current.bin'
subprocess.run([str(root/'out/host/linux-x86/bin/sefcontext_compile'),
                '-o', str(compiled), str(context_text)], check=True)
info = (image_dir/'system_image_info.txt').read_text()
info = re.sub(r'^system_selinux_fc=.*$', 'system_selinux_fc='+str(compiled), info, flags=re.M)
current_info = image_dir/'system_image_info.current.txt'
current_info.write_text(info)
image = image_dir/'current/system.img'
image.parent.mkdir(exist_ok=True)
env = os.environ.copy()
env['PATH'] = str(root/'out/host/linux-x86/bin')+':'+env['PATH']
subprocess.run([str(root/'out/host/linux-x86/bin/build_image'),
    '--input-directory-filter-file', str(file_list), str(product/'system'),
    str(current_info), str(image), str(product/'system')], cwd=root, env=env, check=True)
assert image.stat().st_size > 1024**3
shutil.copy2(image, product/'system.img')
(perf/'rom-image-rebuild.json').write_text(json.dumps({
    'mode': 'repack existing compiled platform with current staged runtime',
    'image_files': len(paths), 'system_sparse_sha256': sha(image),
    'contexts': {str(p.relative_to(product)): sha(p) for p in contexts},
    'source_configs': {target: sha(common/source) for target, source in copies.items()},
}, indent=2)+'\n')
print('System image rebuilt:', image, flush=True)
