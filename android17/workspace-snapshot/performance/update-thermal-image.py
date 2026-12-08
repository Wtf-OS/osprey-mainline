from pathlib import Path
import hashlib
import json
import subprocess

base = Path(__file__).resolve().parents[1]
root = Path.home()/'osprey-port/lineage'
raw = Path.home()/'osprey-port/android17-package/system.raw.img'
manifest = json.loads((base/'package/manifest.json').read_text())
with raw.open('rb') as stream:
    assert hashlib.file_digest(stream,'sha256').hexdigest() == manifest['system_sha256']
stage = base/'performance/thermal-dependencies'
files = json.loads((stage/'manifest.json').read_text())
context = stage/'vendor.selinux'
context.write_bytes(b'u:object_r:vendor_file:s0\0')
commands = []
for name, expected in files.items():
    source = root/'out/target/product/osprey/system/vendor/lib'/name
    assert hashlib.sha256(source.read_bytes()).hexdigest() == expected
    target = '/system/vendor/lib/'+name
    commands.extend([f'write {source} {target}', f'set_inode_field {target} mode 0100644',
                     f'ea_set -f {context} {target} security.selinux'])
script = stage/'install.debugfs'
script.write_text('\n'.join(commands)+'\n')
subprocess.run(['debugfs','-w','-f',str(script),str(raw)],check=True)
subprocess.run(['e2fsck','-fn',str(raw)],check=True)
subprocess.run([str(root/'out/host/linux-x86/bin/img2simg'),str(raw),
                str(root/'out/target/product/osprey/system.img')],check=True)
