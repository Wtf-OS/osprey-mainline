from pathlib import Path
import json, hashlib, struct, zlib, shutil

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
c = Path('/home/debian/osprey-port/lineage/device/motorola/msm8916-common/mainline-boot')
boot = (w / 'boot-venus.img').read_bytes()
receipt = json.loads((w / 'camera-venus-boot-receipt.json').read_text())
assert hashlib.sha256(boot).hexdigest() == receipt['after_boot_sha256']
o = 512 * 1024
size = struct.unpack_from('<I', boot, o + 8)[0]
page = struct.unpack_from('<I', boot, o + 36)[0]
payload = boot[o + page:o + page + size]
z = zlib.decompressobj(31)
z.decompress(payload)
assert z.eof and z.unused_data[:4] == bytes.fromhex('d00dfeed')
image = payload[:-len(z.unused_data)]
assert hashlib.sha256(image).hexdigest() == receipt['kernel_sha256']
cmdline = (boot[o + 64:o + 576].split(b'\0', 1)[0] + boot[o + 608:o + 1632].split(b'\0', 1)[0]).decode()
assert 'androidboot.selinux=enforcing' in cmdline and 'rootfstype=ext4 ro init=/init' in cmdline
(c / 'boot-mainline.img').write_bytes(boot)
shutil.copy2(w / 'venus-enc-hfi1.ko', c / 'modules/venus-enc.ko')
manifest = c / 'kernel-artifacts.json'
data = json.loads(manifest.read_text())
data.update(boot_sha256=hashlib.sha256(boot).hexdigest(), kernel_sha256=hashlib.sha256(image).hexdigest(),
            dtb_sha256=hashlib.sha256(z.unused_data).hexdigest(), cmdline=cmdline,
            boot_provenance='Current phone boot with only Venus status enabled; kernel, panel, clocks and lk2nd preserved')
for p in (c / 'modules').glob('*.ko'):
    assert ('vermagic=' + data['kernel_release'] + ' ').encode() in p.read_bytes(), p.name
    data['modules'][p.name] = hashlib.sha256(p.read_bytes()).hexdigest()
manifest.write_text(json.dumps(data, indent=2) + '\n')
print('Canonical boot and encoder prebuilt now match the running Venus test.')
