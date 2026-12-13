from pathlib import Path
import gzip, hashlib, json, shutil, struct, subprocess

base = Path('/home/debian/osprey-port/lineage')
project = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage = project / 'mainline-probe'
repo = base / 'device/motorola/msm8916-common'
dest = repo / 'mainline-boot'
assert not dest.exists()
dest.mkdir()
# Read the known-working kernel module inputs; do not reuse Android 15 binaries.
boot = (stage / 'boot-mainline-android-v58-quota-ipsec.img').read_bytes()
assert boot[:8] == b'ANDROID!'
ks, rs, page = (struct.unpack_from('<I', boot, offset)[0] for offset in (8, 16, 36))
offset = page + ((ks + page - 1) // page) * page
archive = gzip.decompress(boot[offset:offset + rs])
pos = 0
modules = {}
while pos < len(archive):
    assert archive[pos:pos+6] == b'070701'
    header = [int(archive[pos+6+i*8:pos+14+i*8],16) for i in range(13)]
    size, namesize = header[6], header[11]
    name = archive[pos+110:pos+110+namesize-1].decode()
    start = (pos+110+namesize+3)&~3
    data = archive[start:start+size]
    pos = (start+size+3)&~3
    if name == 'TRAILER!!!': break
    assert not name.startswith('/') and '..' not in Path(name).parts
    if name.endswith('.ko'):
        leaf = Path(name).name
        assert leaf not in modules or modules[leaf] == data
        modules[leaf] = data
for folder in (stage/'bluetooth-modules', project/'strict-runtime'):
    for path in folder.glob('*.ko'):
        modules[path.name] = path.read_bytes()
asset = dest/'modules'
asset.mkdir()
for name,data in modules.items(): (asset/name).write_bytes(data)
(dest/'.gitignore').write_text('modules/\nfirmware/\n')
firmware = dest/'firmware'
firmware.mkdir()
for name in ['a300_pfp.fw','a300_pm4.fw']:
    shutil.copyfile(base/'vendor/motorola/msm8916-common/proprietary/vendor/firmware'/name, firmware/name)
for name in ['init.osprey.rc','fstab.osprey','osprey-hardware.sh','ueventd.osprey.rc']:
    shutil.copyfile(project/'android16-port'/name, dest/name)
product = repo/'mainline.mk'
text = product.read_text()
assert 'mainline-boot' not in text
entries = [('init.osprey.rc','root/init.osprey.rc'), ('fstab.osprey','system/vendor/etc/fstab.osprey'),
           ('osprey-hardware.sh','system/vendor/bin/osprey-hardware.sh'), ('ueventd.osprey.rc','system/vendor/etc/ueventd.rc')]
entries += [('modules/'+name, 'system/vendor/lib/modules/'+name) for name in sorted(modules)]
entries += [('firmware/'+name,'system/vendor/firmware/qcom/'+name) for name in ['a300_pfp.fw','a300_pm4.fw']]
text += '\nPRODUCT_COPY_FILES += \\\n' + ' \\\n'.join('    device/motorola/msm8916-common/mainline-boot/'+src+':'+target for src,target in entries) + '\n'
product.write_text(text)
board = base/'device/motorola/osprey/BoardConfig.mk'
board.write_text(board.read_text()+'\nBOARD_ROOT_EXTRA_FOLDERS += firmware metadata\n')
receipt = dict(kernel_input_sha256=hashlib.sha256(boot).hexdigest(),modules={n:hashlib.sha256(d).hexdigest() for n,d in modules.items()})
(dest/'inputs.json').write_text(json.dumps(receipt,indent=2)+'\n')
for path,files in [(repo,['mainline.mk','mainline-boot']), (board.parent,['BoardConfig.mk'])]:
    subprocess.run(['git','-C',str(path),'add',*files],check=True)
    subprocess.run(['git','-C',str(path),'commit','-m','feat(mainline): configure normal Android 16 partition boot'],check=True)
print('Prepared',len(modules),'kernel modules; no initramfs generated')
