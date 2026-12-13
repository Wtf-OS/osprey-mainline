from pathlib import Path
import hashlib
import struct
import sys

workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
original = (workspace / 'usb-aio-fix-20261003/boot-before.img').read_bytes()
assert original[:8] == b'ANDROID!'
fields = struct.unpack_from('<10I', original, 8)
page = fields[7]
assert page == 2048 and fields[8] > 0
sizes = [fields[0], fields[2], fields[4], fields[8]]
parts = []
position = page
for size in sizes:
    parts.append(original[position:position + size])
    position += (size + page - 1) // page * page

def digest(payloads):
    value = hashlib.sha1()
    for payload in payloads:
        value.update(payload)
        value.update(struct.pack('<I', len(payload)))
    return value.digest()

assert digest(parts) == original[576:596], 'Original image digest mismatch'
parts[0] = Path('/home/debian/osprey-port/lineage/out/target/product/osprey/obj/KERNEL_OBJ/arch/arm/boot/zImage').read_bytes()
assert len(parts[0]) > 6_000_000
header = bytearray(original[:page])
struct.pack_into('<I', header, 8, len(parts[0]))
header[576:608] = digest(parts) + bytes(12)
image = bytes(header)
for payload in parts:
    image += payload + bytes((-len(payload)) % page)
assert len(image) <= len(original), 'Image exceeds boot partition'
image += bytes(len(original) - len(image))
output = workspace / (sys.argv[1] if len(sys.argv) > 1 else 'boot-cgroup-fix-20261003.img')
output.write_bytes(image)
print(output.name, len(image), hashlib.sha256(image).hexdigest())

