from pathlib import Path
import hashlib
import json
import struct

here = Path(__file__).parent
common = Path.home() / 'osprey-port/lineage/device/motorola/msm8916-common/mainline-boot'

def sha(data):
    return hashlib.sha256(data).hexdigest()

def enforce(data):
    offset = 512 * 1024
    assert len(data) == 16 * 1024 * 1024
    assert data[offset:offset + 8] == b'ANDROID!'
    assert struct.unpack_from('<I', data, offset + 16)[0] == 0
    assert struct.unpack_from('<I', data, offset + 36)[0] == 2048
    fields = [(offset + 64, offset + 576), (offset + 608, offset + 1632)]
    cmdline = b''.join(data[a:b].split(b'\0', 1)[0] for a, b in fields)
    assert cmdline.count(b'enforcing=0') + cmdline.count(b'enforcing=1') == 1
    assert cmdline.count(b'androidboot.selinux=permissive') + cmdline.count(b'androidboot.selinux=enforcing') == 1
    cmdline = cmdline.replace(b'enforcing=0', b'enforcing=1').replace(
        b'androidboot.selinux=permissive', b'androidboot.selinux=enforcing')
    assert b'rootfstype=ext4 rw init=/init' in cmdline or b'rootfstype=ext4 ro init=/init' in cmdline
    cmdline = cmdline.replace(b'rootfstype=ext4 rw init=/init', b'rootfstype=ext4 ro init=/init')
    assert b'lk2nd.pass-simplefb=1' in cmdline and b'root=/dev/mmcblk0p41' in cmdline
    assert len(cmdline) < 1536
    result = bytearray(data)
    result[fields[0][0]:fields[0][1]] = cmdline[:512].ljust(512, b'\0')
    result[fields[1][0]:fields[1][1]] = cmdline[512:].ljust(1024, b'\0')
    assert result[:offset + 64] == data[:offset + 64]
    assert result[offset + 576:offset + 608] == data[offset + 576:offset + 608]
    assert result[offset + 1632:] == data[offset + 1632:]
    return bytes(result), cmdline.decode()

before = (here / 'boot-before-enforcing.img').read_bytes()
assert sha(before) == '39ebdd53ea65982f4cfc25d6a75ca73c790cf39bf17f92db50872ffcfb2a7525'
after, cmdline = enforce(before)
(here / 'boot-enforcing.img').write_bytes(after)
# Future ROM packaging also starts enforcing, without replacing its kernel/DTB.
manifest = json.loads((common / 'kernel-artifacts.json').read_text())
source = (common / 'boot-mainline.img').read_bytes()
assert sha(source) == manifest['boot_sha256']
source_after, source_cmdline = enforce(source)
(common / 'boot-mainline.img').write_bytes(source_after)
manifest.update(boot_sha256=sha(source_after), cmdline=source_cmdline)
(common / 'kernel-artifacts.json').write_text(json.dumps(manifest, indent=2) + '\n')
(here / 'enforcing-boot-receipt.json').write_text(json.dumps({
    'before_sha256': sha(before), 'after_sha256': sha(after),
    'cmdline': cmdline, 'unchanged': ['lk2nd', 'kernel', 'dtb', 'ramdisk'],
}, indent=2) + '\n')
print('Enforcing boot SHA256:', sha(after))
