import json
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

root = Path('/home/debian/osprey-port/lineage')
save = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android15-backup-before16/source-state')
backup = save / 'project-git-metadata.tar.gz'
if not backup.exists():
    subprocess.run(['tar', '-czf', str(backup), '-C', str(root / '.repo'), 'projects'], check=True)
manifest = ET.parse(root / '.repo/local_manifests/osprey-donor.xml')
tree = manifest.getroot()
if not any(r.get('name') == 'wtfos' for r in tree.findall('remote')):
    ET.SubElement(tree, 'remote', name='wtfos', fetch='https://github.com/Wtf-OS/')
for project in tree.findall('project'):
    if project.get('path', '').startswith(('device/motorola/', 'kernel/motorola/')):
        project.set('remote', 'wtfos')
manifest.write(root / '.repo/local_manifests/osprey-donor.xml', encoding='UTF-8', xml_declaration=True)
for row in json.loads((save / 'projects.json').read_text()):
    subprocess.run(['git', '-C', str(root / row['path']), 'config', 'core.autocrlf', 'false'], check=True)
log = Path('/home/debian/osprey-port/android16-sync.log')
with log.open('a') as stream:
    result = subprocess.run(['repo', 'sync', '-c', '-d', '-j2', '--no-tags', '--no-clone-bundle', '--force-sync', 'art', 'build/blueprint'], cwd=root, stdout=stream, stderr=subprocess.STDOUT)
    if result.returncode == 0:
        result = subprocess.run(['repo', 'sync', '-c', '-d', '-j8', '--no-tags', '--no-clone-bundle'], cwd=root, stdout=stream, stderr=subprocess.STDOUT)
print('Sync exit:', result.returncode, 'log:', log, flush=True)
raise SystemExit(result.returncode)
