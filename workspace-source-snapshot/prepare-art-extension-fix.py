from pathlib import Path
import hashlib, json, shutil, struct
workspace=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
compiled=workspace/'launch-measurements/phone-matched-art/framework'
folder=workspace/'art-extension-fix-20261003'
files=[('arm/boot-framework-adservices.art','extension.art'),('arm/boot-framework-adservices.oat','extension.oat'),('boot-framework-adservices.vdex','extension.vdex')]
checks={}
for source,name in files:
    target=folder/name
    shutil.copyfile(compiled/source,target)
    checks[name]=hashlib.sha256(target.read_bytes()).hexdigest()
assert struct.unpack_from('<I',(folder/'extension.art').read_bytes(),12)[0]==26
assert struct.unpack_from('<I',(folder/'extension-before.art').read_bytes(),12)[0]==29
saved=dict((line.split()[1],line.split()[0]) for line in (workspace/'launch-measurements/phone-art-classpath-sha256.txt').read_text(encoding='utf-8-sig').splitlines())
locations=(workspace/'launch-measurements/phone-bootclasspath.txt').read_text(encoding='utf-8-sig').strip().split(':')
(folder/'expected-bcp-sha256.txt').write_text(''.join(saved[name]+'  '+name+'\n' for name in locations))
commands=['#!/system/bin/sh','set -eu','sha256sum -c /data/local/tmp/art-extension-fix/expected-bcp-sha256.txt',
 "echo '9511193091c16b4c33c3639445f1be022514dae9a48fa09dfe35f6d5e08a4e1c  /system/framework/arm/boot.art' | sha256sum -c -",
 'backup=/data/local/tmp/osprey-art-extension-backup-20261003','mkdir -p "$backup"']
for relative,name in files:
    commands += [f"echo '{checks[name]}  /data/local/tmp/art-extension-fix/{name}' | sha256sum -c -",f'cp -p /system/framework/{relative} "$backup/{name}"']
commands += ['mount -o remount,rw /',"trap 'sync; if ! mount -o remount,ro /; then echo System_remains_rw_until_reboot >&2; fi' EXIT"]
for relative,name in files:
    target='/system/framework/'+relative
    commands += [f'cp /data/local/tmp/art-extension-fix/{name} {target}.new',f'chown 0:0 {target}.new',f'chmod 644 {target}.new',f'chcon u:object_r:system_file:s0 {target}.new',f'mv {target}.new {target}']
commands += ['sync','sha256sum /system/framework/arm/boot-framework-adservices.art /system/framework/arm/boot-framework-adservices.oat /system/framework/boot-framework-adservices.vdex']
(folder/'install.sh').write_text('\n'.join(commands)+'\n')
(folder/'hashes.json').write_text(json.dumps(checks,indent=2)+'\n')
print(json.dumps(checks,indent=2))
