from pathlib import Path
import hashlib
import json
import subprocess
import zipfile

folder = Path(__file__).resolve().parents[1]/'package'
manifest = json.loads((folder/'manifest.json').read_text())
entry = manifest['packages'][0]
path = folder/entry['file']
with path.open('rb') as stream:
    assert hashlib.file_digest(stream, 'sha256').hexdigest() == entry['sha256']
assert path.stat().st_size == entry['bytes']
with zipfile.ZipFile(path) as archive:
    names = archive.namelist()
    assert len(names) == len(set(names))
    parts = sorted(n for n in names if n.startswith('system.'))
    assert parts == [f'system.{i:03d}.img' for i in range(145)]
    image_hash = hashlib.sha256()
    size = 0
    for part in parts:
        with archive.open(part) as stream:
            while chunk := stream.read(1024*1024):
                image_hash.update(chunk)
                size += len(chunk)
    assert size == 2432696320
    assert image_hash.hexdigest() == manifest['system_sha256']
    assert hashlib.sha256(archive.read('boot.img')).hexdigest() == manifest['boot_sha256']
    installer = archive.read('META-INF/com/google/android/update-binary')
    subprocess.run(['/bin/sh', '-n'], input=installer, check=True)
    assert manifest['system_sha256'].encode() in installer
    assert manifest['boot_sha256'].encode() in installer
result = {'zip': entry, 'system_bytes': size, 'chunks': len(parts),
          'system_sha256': image_hash.hexdigest(), 'installer_shell_syntax': 'passed',
          'flash_tested': False}
Path(__file__).with_name('rom-zip-verification.json').write_text(json.dumps(result, indent=2)+'\n')
print(json.dumps(result, indent=2))
