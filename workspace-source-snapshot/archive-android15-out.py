from pathlib import Path
import hashlib, json, os, shutil, subprocess, sys, tarfile, zipfile

repo = Path('/home/debian/osprey-port/lineage')
out = repo/'out'
product = out/'target/product/osprey'
workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
backup = workspace/'android15-backup-before16'
archive = backup/'osprey-installed-and-images.tar.gz'
receipt = backup/'verified.json'

def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def idle():
    processes = subprocess.run(['pgrep','-x','ninja|soong_build|make|ckati'],capture_output=True,text=True)
    assert processes.returncode == 1, 'An Android build may be running'

assert repo.resolve() == repo and out.resolve() == out and not out.is_symlink()
idle()
if '--delete' not in sys.argv:
    assert product.is_dir() and not receipt.exists(), 'Backup already verified or product missing'
    assert shutil.disk_usage(workspace).free > 20*1024**3, 'Need 20 GiB free for backup'
    backup.mkdir(exist_ok=True)
    directories = {'system','root','recovery','ramdisk','apex','cache','data','debug_ramdisk','test_harness_ramdisk','dexpreopt_config'}
    selected = [p for p in sorted(product.iterdir()) if
                (p.is_dir() and p.name in directories) or
                (p.is_file() and (p.suffix in {'.img','.raw','.zip','.cpio','.json','.txt','.pb','.sha256sum'} or p.name in {'kernel','ota_metadata'}))]
    assert {'system','system.img','boot.img','recovery.img','kernel'} <= {p.name for p in selected}
    if not archive.exists():
        print('Archiving installed files and final images',flush=True)
        with tarfile.open(archive,'w:gz',compresslevel=1) as tar:
            for path in selected:
                tar.add(path,arcname=path.name)
    hashes={}
    original_hashes={}
    print('Verifying every archived regular file and link against the original',flush=True)
    with tarfile.open(archive,'r:gz') as tar:
        for member in tar:
            path=product/member.name
            assert not Path(member.name).is_absolute() and '..' not in Path(member.name).parts
            if member.isfile() or member.islnk():
                if member.islnk():
                    assert member.linkname in hashes, member.linkname
                    sha=hashes[member.linkname]
                else:
                    with tar.extractfile(member) as stream:
                        sha=hashlib.file_digest(stream,'sha256').hexdigest()
                stat=path.stat(); identity=(stat.st_dev,stat.st_ino)
                if identity not in original_hashes: original_hashes[identity]=digest(path)
                assert sha == original_hashes[identity], member.name
                hashes[member.name]=sha
            elif member.issym():
                assert path.is_symlink() and os.readlink(path)==member.linkname, member.name
    assert {'system.img','boot.img','recovery.img','kernel'} <= hashes.keys()
    assert len(hashes)>1000, 'Incomplete archive'
    shutil.copytree(workspace/'mainline-probe/permanent-package-v58',backup/'mainline-v58')
    shutil.copytree(workspace/'strict-runtime/rollback',backup/'pre-strict-rollback')
    (backup/'strict-runtime').mkdir()
    names=['libprocessgroup.so','libutils.so','netd','netd.rc','mount.sh','xt_policy.ko','xt_u32.ko','xt_quota2.ko','boot-strict.img','boot-quota-ipsec.img']
    for name in names:
        shutil.copyfile(workspace/'strict-runtime'/name,backup/'strict-runtime'/name)
    copied={}
    for path in backup.rglob('*'):
        if not path.is_file() or path==archive: continue
        relative=path.relative_to(backup).as_posix()
        sha=digest(path)
        if relative.startswith('mainline-v58/'):
            original=workspace/'mainline-probe/permanent-package-v58'/path.name
        elif relative.startswith('pre-strict-rollback/'):
            original=workspace/'strict-runtime/rollback'/path.name
        else: original=workspace/'strict-runtime'/path.name
        assert sha==digest(original),relative
        copied[relative]=sha
    for path in (backup/'mainline-v58').glob('*.zip'):
        with zipfile.ZipFile(path) as z: assert z.testzip() is None, path.name
    receipt.write_text(json.dumps({'source':str(out),'archive_sha256':digest(archive),
                                  'product_files':hashes,'copied_files':copied,
                                  'free_before_delete':shutil.disk_usage(repo).free},indent=2)+'\n')
    print('BACKUP_VERIFIED',len(hashes),'product files;',len(copied),'copied artifacts;',backup,flush=True)
else:
    record=json.loads(receipt.read_text())
    assert record['source']==str(out) and digest(archive)==record['archive_sha256']
    for relative,sha in record['copied_files'].items(): assert digest(backup/relative)==sha,relative
    assert {'system.img','boot.img','recovery.img','kernel'} <= record['product_files'].keys()
    assert len(record['product_files'])>1000, 'Installed system backup incomplete'
    for line in Path('/proc/self/mountinfo').read_text().splitlines():
        mount=line.split()[4]
        assert mount!=str(out) and not mount.startswith(str(out)+'/'), 'Mount inside out'
    idle()
    before=record['free_before_delete']
    print('Deleting only '+str(out),flush=True)
    shutil.rmtree(out)
    assert not out.exists()
    after=shutil.disk_usage(repo).free
    record['deleted']=str(out)
    record['reclaimed_bytes']=after-before
    record['free_after_delete']=after
    receipt.write_text(json.dumps(record,indent=2)+'\n')
    print('OUT_REMOVED; reclaimed GiB:',round((after-before)/1024**3,1),'free GiB:',round(after/1024**3,1),flush=True)
