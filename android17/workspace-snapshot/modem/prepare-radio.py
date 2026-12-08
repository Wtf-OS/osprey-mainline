from pathlib import Path
import hashlib, json, shutil, subprocess, zipfile

p = Path(__file__).resolve().parent
root = Path.home()/'osprey-port/lineage'
vendor = root/'out/target/product/osprey/system/vendor'
source = root/'device/motorola/msm8916-common/mainline-modem/radio'
assets = p/'radio-assets'
assets.mkdir(exist_ok=True)
files = {'system/vendor/bin/hw/android.hardware.radio-service.osprey': vendor/'bin/hw/android.hardware.radio-service.osprey',
         'system/vendor/etc/init/osprey-radio.rc': source/'radio.rc',
         'system/vendor/etc/vintf/manifest/osprey-radio.xml': source/'radio.xml',
         'system/vendor/etc/permissions/android.hardware.telephony.radio.access.xml': root/'frameworks/native/data/etc/android.hardware.telephony.radio.access.xml'}
readelf = root/'prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-readelf'
import re
queue = [files['system/vendor/bin/hw/android.hardware.radio-service.osprey']]
while queue:
    binary = queue.pop()
    output = subprocess.check_output([str(readelf), '-d', str(binary)], text=True)
    for name in re.findall(r'NEEDED.*\[(.*?)\]', output):
        key = 'system/vendor/lib/'+name
        if key in files:
            continue
        if name.startswith('android.hardware.radio'):
            files[key] = vendor/'lib'/name
            assert files[key].is_file(), name
            queue.append(files[key])
        else:
            # Bionic is provided by the runtime APEX in this installation.
            assert name in {'libc.so','libm.so','libdl.so'} or (vendor/'lib'/name).exists() or (root/'out/target/product/osprey/system/lib'/name).exists(), name

manifest = {}
modem_manifest=json.loads((p/'v7-manifest.json').read_text())
def sha(path):
    with path.open('rb') as f:
        return hashlib.file_digest(f,'sha256').hexdigest()
for name, path in files.items():
    dest = assets/name
    dest.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, dest)
    manifest[name] = sha(dest)
(assets/'assets.sha256').write_text(''.join(f'{value}  {name}\n' for name,value in manifest.items()))
(p/'radio-manifest.json').write_text(json.dumps(manifest, indent=2)+'\n')
script = '''#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(cat /sys/class/remoteproc/remoteproc1/state)" = running ]
ASSETS=/data/local/tmp/osprey-radio-assets
(cd "$ASSETS" && sha256sum -c assets.sha256)
'''
script += f'[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d \' \' -f1)" = {modem_manifest["modem_boot_sha256"]} ]\n'
for name in manifest:
    mode = '0755' if '/bin/' in name else '0644'
    script += f'mkdir -p "/{Path(name).parent.as_posix()}"\ncp "$ASSETS/{name}" "/{name}.new"\nchmod {mode} "/{name}.new"\nchown 0:0 "/{name}.new"\nchcon u:object_r:vendor_file:s0 "/{name}.new"\nmv "/{name}.new" "/{name}"\n'
script += 'sync\necho "Radio HAL installed; reboot required"\n'
(p/'install-radio.sh').write_text(script)
recovery = '''#!/sbin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
WORK=$(mktemp -d /tmp/osprey-radio.XXXXXX)
trap 'umount "$WORK/root" 2>/dev/null || true; rm -rf "$WORK"' EXIT
unzip -o "$3" -d "$WORK" >/dev/null
(cd "$WORK" && sha256sum -c assets.sha256)
umount /system 2>/dev/null || true
umount /system_root 2>/dev/null || true
mkdir "$WORK/root"
mount -t ext4 -o rw /dev/block/mmcblk0p41 "$WORK/root"
grep -q '^ro.build.version.sdk=37$' "$WORK/root/system/build.prop"
'''
recovery += f'[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d \' \' -f1)" = {modem_manifest["modem_boot_sha256"]} ]\n'
for name in manifest:
    mode='0755' if '/bin/' in name else '0644'
    recovery += f'mkdir -p "$WORK/root/{Path(name).parent.as_posix()}"\ncp "$WORK/{name}" "$WORK/root/{name}.new"\nchmod {mode} "$WORK/root/{name}.new"\nchown 0:0 "$WORK/root/{name}.new"\nchcon u:object_r:vendor_file:s0 "$WORK/root/{name}.new"\nmv "$WORK/root/{name}.new" "$WORK/root/{name}"\n'
recovery += 'sync\numount "$WORK/root"\n'
with zipfile.ZipFile(p/'osprey-a17-radio-v10.zip','w',zipfile.ZIP_DEFLATED,allowZip64=False) as z:
    info=zipfile.ZipInfo('META-INF/com/google/android/update-binary')
    info.external_attr=0o100755 << 16
    z.writestr(info,recovery)
    z.writestr('META-INF/com/google/android/updater-script','# Shell installer\n')
    z.write(assets/'assets.sha256','assets.sha256')
    for name in manifest:
        z.write(assets/name,name)
print(json.dumps(manifest, indent=2))
