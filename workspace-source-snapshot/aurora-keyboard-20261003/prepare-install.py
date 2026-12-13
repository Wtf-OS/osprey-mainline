from pathlib import Path
import hashlib, shutil, struct
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
a=w/'aurora-keyboard-20261003'
f=w/'launch-measurements/phone-matched-art/framework'
locs=(w/'launch-measurements/phone-bootclasspath.txt').read_text(encoding='utf-8-sig').strip().split(':')
boundary=locs.index('/apex/com.android.i18n/javalib/core-icu4j.jar')+1
names=['boot']+['boot-'+Path(x).stem for x in locs[1:boundary]]+['boot-framework-adservices']
assert len(names)==15
assert struct.unpack_from('<I',(f/'arm/boot.art').read_bytes(),12)[0]==14
assert struct.unpack_from('<I',(f/'arm/boot-framework-adservices.art').read_bytes(),12)[0]==26
files=a/'files'; (files/'arm').mkdir(parents=True,exist_ok=True)
shutil.copyfile(a/'framework.jar',files/'framework.jar')
rels=['framework.jar']
for name in names:
    for suffix in ['art','oat','vdex']:
        rel=('' if suffix=='vdex' else 'arm/')+name+'.'+suffix
        assert (f/rel).is_file(), rel
        shutil.copyfile(f/rel,files/rel)
        rels.append(rel)
stage='/data/local/tmp/aurora-ime-fix'
backup='/data/local/tmp/osprey-ime-backup-20261003'
old={loc:sha for sha,loc in (line.split() for line in (a/'classpath-before.txt').read_text(encoding='utf-8-sig').splitlines())}
(a/'expected-bcp-before.txt').write_text(''.join(old[loc]+'  '+loc+'\n' for loc in locs))
(a/'expected-files.txt').write_text(''.join(hashlib.sha256((files/rel).read_bytes()).hexdigest()+'  '+stage+'/files/'+rel+'\n' for rel in rels))
(a/'expected-installed.txt').write_text(''.join(hashlib.sha256((files/rel).read_bytes()).hexdigest()+'  /system/framework/'+rel+'\n' for rel in rels))
s=['#!/system/bin/sh','set -eu',f'sha256sum -c {stage}/expected-bcp-before.txt',f'sha256sum -c {stage}/expected-files.txt',f'mkdir -p {backup}/arm']
for rel in rels:
    s.append(f'cp -p /system/framework/{rel} {backup}/{rel}')
s+=['mount -o remount,rw /','trap \'mount -o remount,ro / || true\' EXIT']
for rel in rels:
    target='/system/framework/'+rel
    s += [f'cp {stage}/files/{rel} {target}.ime-new', f'chown 0:0 {target}.ime-new',f'chmod 644 {target}.ime-new',f'chcon u:object_r:system_file:s0 {target}.ime-new',f'mv {target}.ime-new {target}']
s += ['sync',f'sha256sum -c {stage}/expected-installed.txt']
(a/'install.sh').write_text('\n'.join(s)+'\n')
print('Prepared',len(rels),'files, bytes',sum((files/rel).stat().st_size for rel in rels))
