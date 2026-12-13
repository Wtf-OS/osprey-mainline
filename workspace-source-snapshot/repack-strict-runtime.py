from pathlib import Path
import gzip, hashlib, struct
root=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
old=(root/'strict-runtime/rollback/boot.img').read_bytes()
assert hashlib.sha256(old).hexdigest()=='2562aa14c276e30dcedc052e36019895dafc04db0a3d989b9f5775e52e990e81'
prefix=old[:512*1024]; boot=old[512*1024:]
assert boot[:8]==b'ANDROID!'
ks,rs=struct.unpack_from('<I',boot,8)[0],struct.unpack_from('<I',boot,16)[0]
page=struct.unpack_from('<I',boot,36)[0]
assert page==2048 and struct.unpack_from('<I',boot,24)[0]==0
align=lambda n:(n+page-1)//page*page
kernel=boot[page:page+ks]
raw=gzip.decompress(boot[page+align(ks):page+align(ks)+rs])
result=bytearray(); pos=0; changed=[]
while pos+110<=len(raw):
    h=raw[pos:pos+110]; assert h[:6]==b'070701'
    fields=[int(h[6+i*8:14+i*8],16) for i in range(13)]
    ns,fs=fields[11],fields[6]
    name=raw[pos+110:pos+110+ns]; start=(pos+110+ns+3)&~3; end=start+fs
    body=raw[start:end]
    label=name.rstrip(b'\0').decode().removeprefix('./')
    if label=='probe-init':
        anchor=b'exec /system/bin/init second_stage'
        assert body.count(anchor)==1
        body=body.replace(anchor,b'if [ -f /data/strict-runtime/enabled ]; then\n    LD_LIBRARY_PATH=/sbin /sbin/sh /data/strict-runtime/mount.sh || exit 1\nfi\n'+anchor)
        changed.append(label)
    fields[6]=len(body)
    result+=h[:6]+''.join(f'{v:08x}' for v in fields).encode()+name
    result+=b'\0'*(-len(result)%4); result+=body; result+=b'\0'*(-len(result)%4)
    pos=(end+3)&~3
    if label=='TRAILER!!!':break
assert changed==['probe-init']
result+=b'\0'*(-len(result)%512)
ramdisk=gzip.compress(bytes(result),mtime=0)
header=bytearray(boot[:page]);struct.pack_into('<I',header,16,len(ramdisk))
header[576:608]=hashlib.sha1(kernel+struct.pack('<I',ks)+ramdisk+struct.pack('<I',len(ramdisk))+struct.pack('<I',0)).digest()+b'\0'*12
inner=header+kernel+b'\0'*(align(ks)-ks)+ramdisk+b'\0'*(align(len(ramdisk))-len(ramdisk))
new=prefix+inner; assert len(new)<=len(old)
new+=b'\0'*(len(old)-len(new))
(root/'strict-runtime/boot-strict.img').write_bytes(new)
(root/'mainline-probe/boot-mainline-android-v57-strict-runtime.img').write_bytes(inner)
print(hashlib.sha256(new).hexdigest(),len(new),flush=True)
