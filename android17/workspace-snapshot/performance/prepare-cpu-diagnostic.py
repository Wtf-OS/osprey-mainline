from pathlib import Path
import hashlib
import json
import shutil
import sys

p = Path(__file__).parent
source = Path.home() / 'osprey-port/lineage/device/motorola/msm8916-common/mainline-boot'
receipt = json.loads((source / 'kernel-artifacts.json').read_text())
base = sys.argv[1] if len(sys.argv) == 2 else 'b64bede27e2ae7d4042fcf56ae1552cd7540c6b5bf23d4d4790669daece94ec4'
assert len(base) == 64 and all(c in '0123456789abcdef' for c in base), 'Invalid base boot hash'
assets = p / 'cpu-diagnostic'
assets.mkdir(exist_ok=True)
files = {'boot.img': source / 'boot-mainline.img'}
files.update({f'modules/{name}': source / 'modules' / name for name in receipt['modules']})
hashes = {'boot.img': receipt['boot_sha256']}
hashes.update({f'modules/{name}': digest for name, digest in receipt['modules'].items()})
for name, source_file in files.items():
    assert hashlib.sha256(source_file.read_bytes()).hexdigest() == hashes[name], name
    destination = assets / name
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source_file, destination)
(assets / 'payload.sha256').write_text(''.join(f'{digest}  {name}\n' for name, digest in hashes.items()))
script = '''#!/system/bin/sh
set -eu
cd /data/local/tmp/osprey-cpu-diagnostic
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(cat /sys/class/block/mmcblk0p31/size)" = 32768 ]
[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d ' ' -f1)" = b64bede27e2ae7d4042fcf56ae1552cd7540c6b5bf23d4d4790669daece94ec4 ]
sha256sum -c payload.sha256
dd if=/dev/block/mmcblk0p31 of=boot-before.img bs=4096
tar -cf modules-before.tar -C /vendor/lib modules
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'sync; mount -o remount,ro /' EXIT
for module in modules/*.ko; do
    name=${module##*/}
    cp "$module" "/vendor/lib/modules/$name.new"
    chmod 0644 "/vendor/lib/modules/$name.new"
    chown 0:0 "/vendor/lib/modules/$name.new"
    chcon u:object_r:vendor_file:s0 "/vendor/lib/modules/$name.new"
    mv "/vendor/lib/modules/$name.new" "/vendor/lib/modules/$name"
done
sync
dd if=boot.img of=/dev/block/mmcblk0p31 bs=4096
sync
'''
script = script.replace('b64bede27e2ae7d4042fcf56ae1552cd7540c6b5bf23d4d4790669daece94ec4', base)
script += f'[ "$(sha256sum /dev/block/mmcblk0p31 | cut -d \' \' -f1)" = {receipt["boot_sha256"]} ]\n'
(assets / 'install.sh').write_text(script)
(p / 'cpu-diagnostic-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print('Prepared matching CPU diagnostic kernel and', len(receipt['modules']), 'modules')
