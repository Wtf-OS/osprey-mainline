"""Verify the updated APEX keeps all runtime files except the Bluetooth APK."""
from pathlib import Path
import hashlib
import json
import shutil
import subprocess
import zipfile

workspace = Path(__file__).resolve().parent.parent.parent
root = Path.home()/'osprey-port/lineage'
work = Path.home()/'osprey-port/bluetooth-scoped'
stage = workspace/'android17-port/performance/bluetooth-scan-response'
stage.mkdir(exist_ok=True)
old = workspace/'android17-port/diagnostics/20261024-bluetooth/installed-com.android.bt.capex'
new = root/'out/soong/.intermediates/packages/modules/Bluetooth/apex/com.android.bt/android_common_com.android.bt/com.android.bt.capex'
def sha(path): return hashlib.sha256(path.read_bytes()).hexdigest()
assert sha(old) == 'f9cf8017495501f84c9f528bbd5a807c363d370ea509db6f3a29ea0eb1ea3895'
maps = []
for label, path in [('before', old), ('after', new)]:
    with zipfile.ZipFile(path) as archive:
        key = archive.read('apex_pubkey')
        apex = work/(label+'.apex')
        apex.write_bytes(archive.read('original_apex'))
    with zipfile.ZipFile(apex) as archive:
        manifest = archive.read('apex_manifest.pb')
    if label == 'before':
        original_manifest, original_key = manifest, key
    else:
        assert manifest == original_manifest and key == original_key, 'APEX identity changed'
    extracted = work/(label+'-payload-v2')
    assert not extracted.exists(), 'Review previous staging output before rerun'
    subprocess.run([str(root/'out/host/linux-x86/bin/deapexer'), '--debugfs_path',
                    str(root/'out/host/linux-x86/bin/debugfs'), '--fsckerofs_path',
                    str(root/'out/host/linux-x86/bin/fsck.erofs'),
                    'extract', str(apex), str(extracted)], check=True)
    maps.append({p.relative_to(extracted).as_posix():sha(p) for p in extracted.rglob('*') if p.is_file()})
assert maps[0].keys() == maps[1].keys(), 'APEX runtime file list changed'
changed = [name for name in maps[0] if maps[0][name] != maps[1][name]]
assert changed == ['app/Bluetooth@CP2A.260605.016/Bluetooth.apk'], changed
apk_sha = maps[1][changed[0]]
destination = stage/'com.android.bt.capex'
shutil.copyfile(new, destination)
# Keep the next complete system image consistent with the tested module.
shutil.copyfile(new, root/'out/target/product/osprey/system/apex/com.android.bt.capex')
receipt = dict(before_sha256=sha(old), capex_sha256=sha(new), apk_sha256=apk_sha,
               changed_runtime_files=changed, unchanged_runtime_files=len(maps[0])-len(changed))
(stage/'manifest.json').write_text(json.dumps(receipt, indent=2)+'\n')
print(json.dumps(receipt, indent=2))
