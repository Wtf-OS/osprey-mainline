import json
import os
from pathlib import Path
import subprocess

stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
items = json.loads((stage / 'mainline-probe/reconciled-android15.json').read_text())
source = stage / 'mainline-source'
revisions_file = source / 'component-revisions.json'
revisions = json.loads(revisions_file.read_text())
for item in items:
    path = '/home/debian/osprey-port/lineage/' + item['path']
    revisions = [r for r in revisions if r['path'] != path]
    revisions.append(dict(path=path, branch='lineage-22.1-mainline', commit=item['commit']))
revisions_file.write_text(json.dumps(revisions, indent=2) + '\n')
subprocess.run(['git', '-C', str(source), 'add', 'component-revisions.json'], check=True)
if subprocess.run(['git', '-C', str(source), 'diff', '--cached', '--quiet']).returncode:
    subprocess.run(['git', '-C', str(source), 'commit', '-m', 'docs(mainline): pin reconciled graphics and media commits'], check=True)
items.append(dict(worktree=str(source), repository='Wtf-OS/osprey-mainline',
                  commit=subprocess.check_output(['git', '-C', str(source), 'rev-parse', 'HEAD']).decode().strip()))
helper = '!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
git = ['git', '-c', 'credential.helper=', '-c', 'credential.helper=' + helper]
env = dict(os.environ, GCM_INTERACTIVE='never', GIT_TERMINAL_PROMPT='0')
for item in items:
    url = 'https://github.com/' + item['repository'] + '.git'
    path = item['worktree']
    subprocess.run([*git, '-C', path, 'push', url, 'lineage-22.1-mainline:refs/heads/lineage-22.1-mainline'], env=env, check=True)
    remote = subprocess.check_output([*git, '-C', path, 'ls-remote', url, 'refs/heads/lineage-22.1-mainline'], env=env).decode().split()[0]
    assert remote == item['commit'], item['repository']
    item['verified'] = True
    print(item['repository'], remote, 'verified', flush=True)
(stage / 'mainline-probe/reconciled-published.json').write_text(json.dumps(items, indent=2) + '\n')
