from pathlib import Path
import hashlib
import shutil
from collections import Counter

p = Path(__file__).parent
root = Path.home() / 'osprey-port/lineage'
out = root / 'out/target/product/osprey'
stage = p / 'selinux-stage'
stage.mkdir(exist_ok=True)
base = (p / 'selinux-base-hashes.txt').read_text(encoding='utf-8-sig').splitlines()
platform = out / 'system/etc/selinux/plat_sepolicy.cil'
before = p / 'selinux-platform-before-properties.cil'
assert hashlib.sha256(before.read_bytes()).hexdigest() == '63b746f5bc0d141483e5e356b6a5e1d2889976001838ff9039d32008d0e3b764'
def rules(file):
    return Counter(line.strip() for line in file.read_text().splitlines()
                   if line.strip() and not line.lstrip().startswith(';'))
old_rules, new_rules = rules(before), rules(platform)
assert not old_rules - new_rules, 'Unexpected platform policy removal'
assert new_rules - old_rules == Counter({
    '(allow mediacodeclist_generator media_config_prop (file (read getattr map open)))': 1,
    '(policycap memfd_class)': 1,
    '(allow storaged sysfs_block (file (ioctl read getattr lock map open watch watch_reads)))': 1,
    '(allow init sysfs_block (file (write lock append map open)))': 1,
    '(allow kernel device (dir (write add_name remove_name)))': 1,
    '(typetransition kernel device blk_file block_device)': 1,
    '(allow kernel block_device (blk_file (create setattr unlink)))': 1,
    '(allow kernel device (chr_file (create setattr unlink)))': 1,
}), 'Unexpected platform policy additions'
for line in base:
    if '  /' not in line:
        continue
    digest, path = line.split('  ', 1)
    if path in ['/system/etc/selinux/plat_sepolicy.cil', '/vendor/etc/selinux/precompiled_sepolicy.plat_sepolicy_and_mapping.sha256']:
        continue
    source = out / (path.lstrip('/').replace('vendor/', 'system/vendor/', 1) if path.startswith('/vendor/') else path.lstrip('/'))
    assert hashlib.sha256(source.read_bytes()).hexdigest() == digest, f'Platform policy changed: {path}'
files = {f'vendor/etc/selinux/{f.name}': f for f in (out / 'system/vendor/etc/selinux').iterdir() if f.is_file()}
files['system/etc/selinux/plat_sepolicy.cil'] = platform
services = out / 'system/etc/selinux/plat_service_contexts'
before_services = p / 'selinux-services-before-mapper.txt'
assert hashlib.sha256(before_services.read_bytes()).hexdigest() == '27111193bb8883bbc10babac98b8f5d323b72f731f1d20d776348dc9bf3b26a8'
old_services, new_services = rules(before_services), rules(services)
assert not old_services - new_services, 'Unexpected service context removal'
assert new_services - old_services == Counter({'mapper/minigbm u:object_r:hal_graphics_mapper_service:s0': 1}), 'Unexpected service context additions'
files['system/etc/selinux/plat_service_contexts'] = services
files['system/bin/iptables'] = out / 'system/bin/iptables'
common = root / 'device/motorola/msm8916-common'
files['vendor/etc/init/sensors-osprey.rc'] = common / 'mainline-sensors/sensors-osprey.rc'
files['vendor/etc/init/osprey-radio.rc'] = common / 'mainline-modem/radio/radio.rc'
files['vendor/bin/osprey-modem.sh'] = common / 'mainline-modem/osprey-modem.sh'
files['init.osprey.rc'] = common / 'mainline-boot/init.osprey.rc'
files['vendor/etc/init/osprey-modem.rc'] = common / 'mainline-modem/osprey-modem.rc'
files['vendor/etc/fstab.osprey'] = common / 'mainline-boot/fstab.osprey'
files['vendor/etc/audio_effects.xml'] = root / 'frameworks/av/media/libeffects/data/audio_effects.xml'
files['vendor/lib/egl/libEGL_adreno.so'] = common / 'gpu/libEGL_adreno.so'
files['vendor/etc/ueventd.rc'] = common / 'mainline-boot/ueventd.osprey.rc'
assert 'vendor/etc/selinux/precompiled_sepolicy' in files
contexts = files['vendor/etc/selinux/vendor_file_contexts'].read_text()
assert '/dev/dri/renderD[0-9]+' in contexts, 'Mainline file labels missing from build'
for library in ['libgallium_dri', 'libglapi', 'libdrm', 'libminigbm_gralloc', 'libminigbm_gralloc_msm']:
    assert f'/lib(64)?/{library}\\.so u:object_r:same_process_hal_file:s0' in contexts, f'SPHAL label missing: {library}'
for library in ['mapper', 'gralloc']:
    assert f'/hw/{library}\\.minigbm' in contexts, f'SPHAL label missing: {library}'
cil = files['vendor/etc/selinux/vendor_sepolicy.cil'].read_text()
assert '1a98000.dsi.0/backlight' in cil, 'Mainline sysfs labels missing from build'
assert '(allow hal_graphics_composer_default self (netlink_kobject_uevent_socket' in cil, 'Composer uevent rule missing from build'
assert '(type vendor_osprey_rmtfs)' in cil, 'Rmtfs domain missing from build'
assert 'spi0.0/proximity' in cil, 'Sensor labels missing from build'
assert '1c00000.gpu/uevent' in cil, 'GPU uevent label missing from build'
properties = files['vendor/etc/selinux/vendor_property_contexts'].read_text()
assert 'vendor.minigbm.debug u:object_r:vendor_osprey_minigbm_prop:s0 exact string' in properties
assert 'ro.vendor.osprey.mainline_bpf_compat u:object_r:vendor_osprey_bpf_prop:s0 exact bool' in properties
assert '(type vendor_osprey_minigbm_prop)' in cil and '(type vendor_osprey_bpf_prop)' in cil
manifest = []
for name, source in files.items():
    destination = stage / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, destination)
    manifest.append(f'{hashlib.sha256(destination.read_bytes()).hexdigest()}  {name}\n')
(stage / 'payload.sha256').write_text(''.join(manifest))
print('Staged', len(files), 'files; platform policy delta checked against the original rules')
