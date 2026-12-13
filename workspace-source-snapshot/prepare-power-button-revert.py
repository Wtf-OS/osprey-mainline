from pathlib import Path
import hashlib, json, shutil, zipfile
root = Path('/home/debian/osprey-port/lineage')
folder = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/power-button-revert-20261003')
source = root / 'out/target/product/osprey/system/framework/services.jar'
old = folder / 'services-before.jar'
marker = b'WtfOS power DOWN:'
with zipfile.ZipFile(old) as jar:
    assert any(marker in jar.read(name) for name in jar.namelist() if name.endswith('.dex'))
with zipfile.ZipFile(source) as jar:
    assert jar.testzip() is None
    assert not any(marker in jar.read(name) for name in jar.namelist() if name.endswith('.dex'))
new = folder / 'services-fixed.jar'
shutil.copyfile(source, new)
manifest = {name: hashlib.sha256(path.read_bytes()).hexdigest() for name, path in [('before',old),('fixed',new)]}
assert manifest['before'] != manifest['fixed']
(folder / 'hashes.json').write_text(json.dumps(manifest, indent=2) + '\n')
print(json.dumps(manifest, indent=2))
