import json
import pathlib
import subprocess
import shutil
import xml.etree.ElementTree as ET

root = pathlib.Path('/home/debian/osprey-port/lineage')
save = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android15-backup-before16/source-state')
rows = json.loads((save / 'projects.json').read_text())

def run(args, cwd=root):
    subprocess.run(args, cwd=cwd, check=True)

# Stashes preserve tracked edits and untracked inputs together with the archived HEADs.
for row in rows:
    if row['dirty']:
        cwd = root / row['path']
        run(['git', '-c', 'core.fileMode=false', '-c', 'core.autocrlf=false', 'stash', 'push', '-u', '-m', 'android15-before16'], cwd)
        ref = subprocess.check_output(['git', 'rev-parse', 'refs/stash'], cwd=cwd).decode().strip()
        run(['git', 'update-ref', 'refs/archive/android15-dirty', ref], cwd)

local = root / '.repo/local_manifests'
shutil.copytree(local, save / 'local_manifests', dirs_exist_ok=True)
manifest = ET.parse(local / 'osprey-donor.xml')
heads = {r['path']: r['head'] for r in rows}
for project in manifest.getroot().findall('project'):
    path = project.get('path')
    if path in heads:
        project.set('revision', heads[path])
        if path.startswith('device/motorola/'):
            run(['git', 'branch', 'lineage-23.2-mainline', heads[path]], root / path)
            project.set('revision', 'lineage-23.2-mainline')
            # Local migration branch is not published yet. Keep pin for repo sync.
            project.set('revision', heads[path])
manifest.write(local / 'osprey-donor.xml', encoding='UTF-8', xml_declaration=True)
run(['repo', 'init', '-u', 'https://github.com/LineageOS/android.git', '-b', 'lineage-23.2', '--depth=1', '--no-clone-bundle', '--git-lfs'])
log = pathlib.Path('/home/debian/osprey-port/android16-sync.log')
with log.open('w') as stream:
    result = subprocess.run(['repo', 'sync', '-c', '-d', '-j8', '--no-tags', '--no-clone-bundle', '--fail-fast'], cwd=root, stdout=stream, stderr=subprocess.STDOUT)
print('Sync exit:', result.returncode, 'log:', log, flush=True)
raise SystemExit(result.returncode)
