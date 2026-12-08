from pathlib import Path
import hashlib
import json
import struct
import subprocess
import zlib

p = Path(__file__).parent
base = (p.parent / 'modem/boot-a17-modem-v7.img').read_bytes()
base_sha = hashlib.sha256(base).hexdigest()
assert base_sha == '55ce1b445491efbd7dee2ad111ecfab609b072038969833c925f43e140823219'
offset = 512 * 1024
size = struct.unpack_from('<I', base, offset + 8)[0]
page = struct.unpack_from('<I', base, offset + 36)[0]
assert base[offset:offset + 8] == b'ANDROID!' and len(base) == 16 * 1024 * 1024
assert struct.unpack_from('<I', base, offset + 16)[0] == 0
assert struct.unpack_from('<I', base, offset + 24)[0] == 0
kernel = base[offset + page:offset + page + size]
gzip = zlib.decompressobj(31)
gzip.decompress(kernel)
dtb = gzip.unused_data
assert dtb == (p.parent / 'modem/modem-enabled.dtb').read_bytes()
subprocess.run(['dtc', '-q', '-I', 'dts', '-O', 'dtb', '-o', str(p/'probe.dtbo'),
                str(p/'probe-overlay.dts')], check=True)
subprocess.run(['fdtoverlay', '-i', str(p.parent/'modem/modem-enabled.dtb'),
                '-o', str(p/'sensors.dtb'), str(p/'probe.dtbo')], check=True)
new_dtb = (p/'sensors.dtb').read_bytes()
new_kernel = kernel[:-len(dtb)] + new_dtb
assert new_kernel[:-len(new_dtb)] == kernel[:-len(dtb)]
boot = bytearray(base[:offset + page])
struct.pack_into('<I', boot, offset + 8, len(new_kernel))
boot += new_kernel
assert len(boot) <= len(base)
boot += bytes(len(base) - len(boot))
sha1 = hashlib.sha1(new_kernel + struct.pack('<I', len(new_kernel)) + bytes(8)).digest()
boot[offset + 576:offset + 608] = sha1 + bytes(12)
(p/'boot-sensors-v3.img').write_bytes(boot)
receipt = {'base_boot_sha256': hashlib.sha256((p/'boot-sensors-v1.img').read_bytes()).hexdigest(), 'boot_sha256': hashlib.sha256(boot).hexdigest(),
           'change': 'Add GPIO52 sensorhub wake IRQ; identical kernel and lk2nd',
           'module_sha256': hashlib.sha256((p/'stml0xx-accel.ko').read_bytes()).hexdigest()}
(p/'manifest.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
