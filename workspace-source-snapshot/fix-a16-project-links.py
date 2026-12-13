from pathlib import Path
import json
import os
import re
import subprocess

root = Path('/home/debian/osprey-port/lineage')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
log = Path('/home/debian/osprey-port/android16-sync.log')
assert (stage / 'android15-backup-before16/source-state/project-git-metadata.tar.gz').stat().st_size > 0
known = set(subprocess.check_output(['repo', 'list', '-a', '-p'], cwd=root).decode().splitlines())
env = dict(os.environ, GIT_CONFIG_COUNT='1', GIT_CONFIG_KEY_0='core.autocrlf', GIT_CONFIG_VALUE_0='false')
paths = sorted(set(re.findall(r"use `repo sync --force-sync ([^`]+)`", log.read_text())))
paths = [p for p in paths if p not in ('art', 'build/blueprint')]
assert paths, 'No project links to repair'
unknown = set(paths) - known
if unknown:
    raise RuntimeError('Not in active manifest: ' + ', '.join(sorted(unknown)))
old = {r['path']: r for r in json.loads((stage / 'android15-backup-before16/source-state/projects.json').read_text())}
verified = []
for path in paths:
    git = ['git', '-c', 'core.fileMode=false', '-c', 'core.autocrlf=true', '-C', str(root / path)]
    head = subprocess.check_output([*git, 'rev-parse', 'HEAD']).decode().strip()
    assert head == old[path]['head'], 'Unexpected HEAD: ' + path
    dirty = subprocess.check_output([*git, 'status', '--porcelain'])
    assert not dirty, 'Project has unpreserved edits: ' + path
    verified.append(dict(path=path, head=head, clean=True))
(stage / 'android16-port/relink-preflight.json').write_text(json.dumps(verified, indent=2) + '\n')
if '--inspect' in __import__('sys').argv:
    print('Verified clean unchanged HEADs and metadata backup:', len(verified), 'projects')
    raise SystemExit()
(stage / 'android16-port/relinked-projects.json').write_text(json.dumps(paths, indent=2) + '\n')
with log.open('a') as stream:
    for path in paths:
        print('Repairing project link:', path, flush=True)
        subprocess.run(['repo', 'sync', '-c', '-d', '-j2', '--no-tags', '--no-clone-bundle', '--force-sync', path], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
        subprocess.run(['git', '-C', str(root / path), 'config', 'core.autocrlf', 'false'], check=True)
    subprocess.run(['repo', 'sync', '-c', '-d', '-j8', '--no-tags', '--no-clone-bundle'], cwd=root, env=env, stdout=stream, stderr=subprocess.STDOUT, check=True)
print('Android 16 sync complete', flush=True)
