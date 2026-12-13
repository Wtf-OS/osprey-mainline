from pathlib import Path
import hashlib, shutil
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey'); a=w/'aurora-keyboard-20261003'
r=Path('/home/debian/osprey-port/lineage')
shutil.copyfile(r/'out/target/product/osprey/system/framework/services.jar',a/'services.jar')
for p in (a/'backup').rglob('*'):
    if p.is_file() and p.name!='framework.jar':
        dest=w/'launch-measurements/phone-matched-art/framework'/p.relative_to(a/'backup')
        dest.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(p,dest)
new=hashlib.sha256((a/'services.jar').read_bytes()).hexdigest()
stage='/data/local/tmp/aurora-ime-fix'; backup='/data/local/tmp/osprey-ime-services-backup-20261003'
s=['#!/system/bin/sh','set -eu',f'echo "{new}  {stage}/services.jar" | sha256sum -c -','echo "8a96899b6768ef12fea5eb209c6b8ed85819bc51272afefffe3c56d9c8eb16b3  /system/framework/services.jar" | sha256sum -c -',f'mkdir -p {backup}',f'cp -p /system/framework/services.jar {backup}/services.jar','mount -o remount,rw /',"trap 'mount -o remount,ro / || true' EXIT",f'cp {stage}/services.jar /system/framework/services.jar.ime-new','chown 0:0 /system/framework/services.jar.ime-new','chmod 644 /system/framework/services.jar.ime-new','chcon u:object_r:system_file:s0 /system/framework/services.jar.ime-new','mv /system/framework/services.jar.ime-new /system/framework/services.jar','sync',f'echo "{new}  /system/framework/services.jar" | sha256sum -c -']
(a/'install-services.sh').write_text('\n'.join(s)+'\n'); (a/'services.sha256').write_text(new+'\n'); print(new)
