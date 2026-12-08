from pathlib import Path
import struct, zlib, hashlib, subprocess, json, difflib

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
before = (w / 'boot-before-venus.img').read_bytes()
offset = 512 * 1024
assert len(before) == 16 * 1024 * 1024
assert hashlib.sha256(before).hexdigest() == 'ba71906e0f4fc8bb427082b1bb50f995360668d0fdb91e821527b9741f528f79'
assert before[offset:offset + 8] == b'ANDROID!'
fields = struct.unpack_from('<10I', before, offset + 8)
size, _, ramdisk, _, second, _, _, page, version, _ = fields
assert ramdisk == second == version == 0 and page == 2048
payload = before[offset + page:offset + page + size]
z = zlib.decompressobj(31)
z.decompress(payload)
assert z.eof and z.unused_data[:4] == bytes.fromhex('d00dfeed')
kernel = payload[:-len(z.unused_data)]
dtb = w / 'venus-before.dtb'
dtb.write_bytes(z.unused_data)
def status():
    return subprocess.check_output(['fdtget', str(dtb), '/soc@0/video-codec@1d00000', 'status'], text=True).strip()
assert status() == 'disabled'
old_dts = subprocess.check_output(['dtc', '-q', '-s', '-I', 'dtb', '-O', 'dts', str(dtb)], text=True)
subprocess.run(['fdtput', '-t', 's', str(dtb), '/soc@0/video-codec@1d00000', 'status', 'okay'], check=True)
assert status() == 'okay'
new_dts = subprocess.check_output(['dtc', '-q', '-s', '-I', 'dtb', '-O', 'dts', str(dtb)], text=True)
diff = list(difflib.ndiff(old_dts.splitlines(), new_dts.splitlines()))
removed = [l[2:].strip() for l in diff if l.startswith('- ')]
added = [l[2:].strip() for l in diff if l.startswith('+ ')]
assert removed == ['status = "disabled";'] and added == ['status = "okay";'], (removed, added)
new_payload = kernel + dtb.read_bytes()
old_id = hashlib.sha1(payload + struct.pack('<III', size, 0, 0)).digest()
assert before[offset + 576:offset + 596] == old_id
end = offset + page + ((size + page - 1) // page) * page
assert not any(before[end:]), 'Unexpected trailing boot payload'
result = bytearray(before[:offset + page])
struct.pack_into('<I', result, offset + 8, len(new_payload))
result[offset + 576:offset + 608] = hashlib.sha1(new_payload + struct.pack('<III', len(new_payload), 0, 0)).digest().ljust(32, b'\0')
result += new_payload
assert len(result) <= len(before)
result += bytes(len(before) - len(result))
assert result[:offset] == before[:offset]
assert result[offset + 64:offset + 576] == before[offset + 64:offset + 576]
assert result[offset + 608:offset + page] == before[offset + 608:offset + page]
(w / 'boot-venus.img').write_bytes(result)
(w / 'venus-after.dtb').write_bytes(dtb.read_bytes())
(w / 'venus-before.dtb').write_bytes(z.unused_data)
receipt = {'before_boot_sha256': hashlib.sha256(before).hexdigest(),
           'after_boot_sha256': hashlib.sha256(result).hexdigest(),
           'kernel_sha256': hashlib.sha256(kernel).hexdigest(),
           'dtb_change': '/soc@0/video-codec@1d00000/status: disabled -> okay',
           'unchanged': ['lk2nd', 'kernel', 'cmdline', 'all other DTB properties']}
(w / 'camera-venus-boot-receipt.json').write_text(json.dumps(receipt, indent=2) + '\n')
print(json.dumps(receipt, indent=2))
