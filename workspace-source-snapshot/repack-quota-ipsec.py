from pathlib import Path
import hashlib, struct, zlib
r=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
old=(r/'strict-runtime/boot-strict.img').read_bytes()
assert hashlib.sha256(old).hexdigest()=='415478b0ed72290106452c838fb615c0b253845683f840c46de75ea647f1c9f4'
prefix=old[:512*1024]; boot=old[512*1024:]
page=struct.unpack_from('<I',boot,36)[0]
ks=struct.unpack_from('<I',boot,8)[0]; rs=struct.unpack_from('<I',boot,16)[0]
assert boot[:8]==b'ANDROID!' and page==2048
align=lambda n:(n+page-1)//page*page
old_kernel=boot[page:page+ks]
dec=zlib.decompressobj(16+zlib.MAX_WBITS); dec.decompress(old_kernel)
dtb=dec.unused_data
assert dtb[:4]==b'\xd0\x0d\xfe\xed', dtb[:16]
kernel=Path('/home/debian/osprey-port/mainline-probe-out/arch/arm64/boot/Image.gz').read_bytes()+dtb
ramdisk=boot[page+align(ks):page+align(ks)+rs]
header=bytearray(boot[:page]); struct.pack_into('<I',header,8,len(kernel))
header[576:608]=hashlib.sha1(kernel+struct.pack('<I',len(kernel))+ramdisk+struct.pack('<I',rs)+struct.pack('<I',0)).digest()+b'\0'*12
inner=header+kernel+b'\0'*(align(len(kernel))-len(kernel))+ramdisk+b'\0'*(align(rs)-rs)
new=prefix+inner
assert len(new)<=len(old)
new+=b'\0'*(len(old)-len(new))
assert new[:512*1024]==prefix and ramdisk==boot[page+align(ks):page+align(ks)+rs]
(r/'strict-runtime/boot-quota-ipsec.img').write_bytes(new)
(r/'mainline-probe/boot-mainline-android-v58-quota-ipsec.img').write_bytes(inner)
print('v58 boot:',len(new),hashlib.sha256(new).hexdigest(),flush=True)
