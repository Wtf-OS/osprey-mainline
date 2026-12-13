from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
import hashlib
import tarfile
import sys

workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
root = Path('/home/debian/osprey-port/lineage')
product = root / 'out/target/product/osprey'
system = product / 'system'
assert (root / 'out/soong/dexpreopt/uffd_gc_flag.txt').read_text() == ''
assert 'ro.dalvik.vm.enable_uffd_gc=true' not in (system / 'build.prop').read_text()
assert 'ro.dalvik.vm.enable_uffd_gc=false' in (system / 'product/etc/build.prop').read_text()
compiled = Path(sys.argv[1]) if len(sys.argv) > 1 else system
files = sorted((compiled / 'framework/arm').glob('boot*'))
files += sorted((compiled / 'framework').glob('boot*.vdex'))
assert files and (compiled / 'framework/arm/boot.art').stat().st_size > 100000
checks = []
for list_name in ['phone-art-classpath-sha256.txt', 'phone-apex-sha256.txt']:
    for line in (workspace / 'launch-measurements' / list_name).read_text(encoding='utf-8-sig').splitlines():
        parts = line.split()
        if len(parts) != 2:
            continue
        digest, name = parts
        built = product / name.lstrip('/')
        if not built.is_file() and name.startswith('/system/'):
            built = product / 'obj/PACKAGING/target_files_intermediates/lineage_osprey-target_files/SYSTEM' / name.removeprefix('/system/')
        assert built.is_file(), name
        assert hashlib.sha256(built.read_bytes()).hexdigest() == digest, name
        if name.startswith('/system/'):
            checks.append(f'{digest}  {name.removeprefix("/system/")}')
payload = workspace / 'launch-measurements/art-gc-payload.tar'
with tarfile.open(payload, 'w') as archive:
    for path in files:
        info = archive.gettarinfo(str(path), str(path.relative_to(compiled)))
        info.uid = info.gid = 0
        info.uname = info.gname = 'root'
        info.mode = 0o777 if info.issym() else 0o644
        with path.open('rb') as source:
            archive.addfile(info, None if info.issym() else source)
payload_hash = hashlib.sha256(payload.read_bytes()).hexdigest()
apply = f'''#!/sbin/sh
set -e
echo '{payload_hash}  /tmp/osprey-art.tar' | sha256sum -c -
mkdir -p /system_root
if ! grep -q ' /system_root ' /proc/mounts; then
    mount -t ext4 -o rw /dev/block/bootdevice/by-name/system /system_root
fi
mount -o remount,rw /system_root
SYS=/system_root/system
[ -f "$SYS/build.prop" ] && [ -f "$SYS/framework/arm/boot.art" ]
cd "$SYS"
sha256sum -c /tmp/osprey-art-expected.txt
if ! grep -q ' /data ' /proc/mounts; then mount /data; fi
backup=/data/local/tmp/osprey-art-gc-backup-20261003
mkdir -p "$backup"
if [ ! -f "$backup/complete" ]; then
    tar -cf "$backup/original-art.tar" framework/arm/boot* framework/boot*.vdex build.prop product/etc/build.prop
    touch "$backup/complete"
fi
tar -xf /tmp/osprey-art.tar -C "$SYS"
for prop in build.prop product/etc/build.prop; do
    [ -f "$SYS/$prop" ]
    mkdir -p "$backup/$(dirname "$prop")"
    [ -f "$backup/$prop" ] || cp -p "$SYS/$prop" "$backup/$prop"
    sed '/^ro.dalvik.vm.enable_uffd_gc=/d' "$SYS/$prop" > "$SYS/$prop.art-new"
    echo 'ro.dalvik.vm.enable_uffd_gc=false' >> "$SYS/$prop.art-new"
    chown 0:0 "$SYS/$prop.art-new"
    chmod 0644 "$SYS/$prop.art-new"
    chcon u:object_r:system_file:s0 "$SYS/$prop.art-new"
    mv "$SYS/$prop.art-new" "$SYS/$prop"
done
chcon -h u:object_r:system_file:s0 "$SYS"/framework/arm/boot* "$SYS"/framework/boot*.vdex
sync
echo "ART installed; backup: $backup"
'''
template = workspace / 'osprey-init-usb-vm-20261003-TWRP.zip'
with ZipFile(template) as previous:
    binary = previous.read('META-INF/com/google/android/update-binary')
    assertion = previous.read('META-INF/com/google/android/updater-script').decode().splitlines()[0]
script = assertion + '''
ui_print("Installing osprey ART GC compatibility fix");
package_extract_file("art.tar", "/tmp/osprey-art.tar") || abort("Cannot extract ART files");
package_extract_file("expected.txt", "/tmp/osprey-art-expected.txt") || abort("Cannot extract compatibility checks");
package_extract_file("apply.sh", "/tmp/osprey-art-apply.sh") || abort("Cannot extract installer");
run_program("/sbin/sh", "/tmp/osprey-art-apply.sh") == "0" || abort("ART installation failed; check recovery log");
ui_print("ART installed. Reboot to Wtf!OS.");
'''
output = workspace / ('osprey-art-gc-20261003-v3-TWRP.zip' if len(sys.argv) > 1 else 'osprey-art-gc-20261003-v2-TWRP.zip')
with ZipFile(output, 'w', ZIP_DEFLATED) as package:
    package.writestr('META-INF/com/google/android/update-binary', binary)
    package.writestr('META-INF/com/google/android/updater-script', script)
    package.writestr('apply.sh', apply)
    package.writestr('expected.txt', '\n'.join(checks) + '\n')
    package.write(payload, 'art.tar')
print(output.name, output.stat().st_size, hashlib.sha256(output.read_bytes()).hexdigest())
