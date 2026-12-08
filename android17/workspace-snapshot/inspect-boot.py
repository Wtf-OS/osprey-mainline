from pathlib import Path
import struct,zlib,subprocess
p=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port')
b=(p/'sensors/boot-sensors-v5.img').read_bytes();o=524288;page=struct.unpack_from('<I',b,o+36)[0];size=struct.unpack_from('<I',b,o+8)[0]
z=zlib.decompressobj(31);z.decompress(b[o+page:o+page+size]); (p/'validated.dtb').write_bytes(z.unused_data)
subprocess.run(['dtc','-q','-I','dtb','-O','dts',str(p/'validated.dtb'),'-o',str(p/'validated.dts')],check=True)
print('header',struct.unpack_from('<10I',b,o+8))
print('cmdline',b[o+64:o+576].split(b'\0')[0]+b[o+608:o+1632].split(b'\0')[0])