"""Check the final archive and published manifest references before handoff."""
from pathlib import Path
import hashlib
import json
import xml.etree.ElementTree as ET
import zipfile

workspace = Path(__file__).resolve().parent.parent.parent
source = workspace/'mainline-source/android17'
receipt = json.loads((source/'package-receipt.json').read_text())
package = receipt['packages'][0]
archive = workspace/'android17-port/package'/package['file']
with archive.open('rb') as handle:
    assert hashlib.file_digest(handle, 'sha256').hexdigest() == package['sha256']
assert archive.stat().st_size == package['bytes']
with zipfile.ZipFile(archive) as zipped:
    assert len(zipped.namelist()) == len(set(zipped.namelist()))
    assert hashlib.sha256(zipped.read('boot.img')).hexdigest() == receipt['boot_sha256']
    chunks = sorted(name for name in zipped.namelist() if name.startswith('system.'))
    assert chunks == [f'system.{i:03}.img' for i in range(145)]
    digest = hashlib.sha256()
    size = 0
    for name in chunks:
        with zipped.open(name) as handle:
            while data := handle.read(1024*1024):
                digest.update(data)
                size += len(data)
    assert size == 2432696320 and digest.hexdigest() == receipt['system_sha256']
    installer = zipped.read('META-INF/com/google/android/update-binary').decode()
    assert 'gzip -c' not in installer and 'Data is not formatted' in installer
    assert receipt['boot_sha256'] in installer and receipt['system_sha256'] in installer
assert (source/'pinned-manifest.xml').read_bytes() == (workspace/'manifest-docs/a17.xml').read_bytes()
manifest = ET.parse(source/'pinned-manifest.xml').getroot()
projects = {p.get('path', p.get('name')):p for p in manifest.findall('project')}
assert len(projects) == len(manifest.findall('project'))
for component in json.loads((source/'component-revisions.json').read_text()):
    assert component['verified'] and component['branch'] == 'lineage-24.0-mainline'
    if component['project'] not in ('kernel/mainline', 'external/libcamera'):
        assert projects[component['project']].get('revision') == component['commit']
        assert projects[component['project']].get('remote') == 'wtfos-a17'
for queue in json.loads((source/'patch-components.json').read_text()):
    assert projects[queue['path']].get('revision') == queue['base_commit']
    assert queue['patches'] and all((source/p).is_file() for p in queue['patches'])
for name in ('build.sh', 'build-kernel.sh', 'prepare-kernel.py', 'package.py', 'kernel.config', 'kernel-modules.json'):
    assert (source/name).read_bytes() == (workspace/'android17-port'/name).read_bytes()
print('Archive checksums, 145 system chunks, installer and pinned source references verified.')
print('ZIP:', archive, package['bytes'], package['sha256'])
