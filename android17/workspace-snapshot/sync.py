import json
import os
import pathlib
import subprocess
import xml.etree.ElementTree as ET

ROOT = pathlib.Path('/home/debian/osprey-port/lineage')
STAGE = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
SAVE = STAGE / 'android16-backup-before17/source-state'
REPO = pathlib.Path('/home/debian/bin/repo')
rows = json.loads((SAVE / 'projects.json').read_text())
env = dict(os.environ, PATH=str(REPO.parent) + ':' + os.environ['PATH'])

for row in rows:
    if row['dirty'] and row['path'] != 'system/qcom':
        cwd = ROOT / row['path']
        subprocess.run(['git', 'stash', 'push', '-u', '-m', 'android16-before17'], cwd=cwd, check=True)
        ref = subprocess.check_output(['git', 'rev-parse', 'refs/stash'], cwd=cwd).decode().strip()
        subprocess.run(['git', 'update-ref', 'refs/archive/android16-dirty', ref], cwd=cwd, check=True)
        subprocess.run(['git', 'config', 'core.autocrlf', 'false'], cwd=cwd, check=True)

manifest_path = ROOT / '.repo/local_manifests/osprey-donor.xml'
manifest = ET.parse(manifest_path)
heads = {row['path']: row['head'] for row in rows}
for project in manifest.getroot().findall('project'):
    if project.get('path') in heads:
        project.set('revision', heads[project.get('path')])
manifest.write(manifest_path, encoding='UTF-8', xml_declaration=True)
subprocess.run([str(REPO), 'init', '-u', 'https://github.com/LineageOS/android.git',
                '-b', 'lineage-24.0', '--depth=1', '--no-clone-bundle', '--git-lfs'],
               cwd=ROOT, env=env, check=True)
log = pathlib.Path('/home/debian/osprey-port/android17-sync.log')
with log.open('w') as stream:
    result = subprocess.run([str(REPO), 'sync', '-c', '-d', '-j8', '--no-tags',
                             '--no-clone-bundle', '--fail-fast'], cwd=ROOT,
                            env=env, stdout=stream, stderr=subprocess.STDOUT)
print('Sync exit:', result.returncode, 'log:', log, flush=True)
raise SystemExit(result.returncode)
