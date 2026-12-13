from pathlib import Path
import hashlib, shutil, subprocess
w=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
r=Path('/home/debian/osprey-port/lineage')
c=w/'launch-measurements/phone-art-classpath-sha256.txt'
shutil.copyfile(c,w/'aurora-keyboard-20261003/classpath-before.txt')
locations=set((w/'launch-measurements/phone-bootclasspath.txt').read_text(encoding='utf-8-sig').strip().split(':'))
checks=[]
changed=[]
for line in c.read_text(encoding='utf-8-sig').splitlines():
    old, loc=line.split()
    if loc not in locations:
        checks.append(old+'  '+loc)
        continue
    p=r/'out/target/product/osprey'/loc.lstrip('/')
    if not p.is_file():
        p=r/'out/target/product/osprey/obj/PACKAGING/target_files_intermediates/lineage_osprey-target_files/SYSTEM'/loc.removeprefix('/system/')
    new=hashlib.sha256(p.read_bytes()).hexdigest()
    if new!=old:
        assert loc=='/system/framework/framework.jar', loc
        changed.append(loc)
    checks.append(new+'  '+loc)
assert changed==['/system/framework/framework.jar'], changed
c.write_text('\n'.join(checks)+'\n')
shutil.copyfile(c,w/'aurora-keyboard-20261003/classpath-after.txt')
shutil.copyfile(r/'out/target/product/osprey/system/framework/framework.jar',w/'aurora-keyboard-20261003/framework.jar')
subprocess.run(['python3',str(w/'build-phone-art.py'),'--extension-only'],check=True)
for src,dst in [('framework/arm/boot-framework-adservices.art','extension.art'),('framework/arm/boot-framework-adservices.oat','extension.oat'),('framework/boot-framework-adservices.vdex','extension.vdex')]:
    shutil.copyfile(w/'launch-measurements/phone-matched-art'/src,w/'aurora-keyboard-20261003'/dst)
print('Framework and matching extension prepared')

