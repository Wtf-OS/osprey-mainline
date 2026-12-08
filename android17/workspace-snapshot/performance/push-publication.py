"""Push Android 17 commits to existing Wtf-OS repositories and verify heads."""
from pathlib import Path
import json
import os
import subprocess

here = Path(__file__).resolve().parent
workspace = here.parent.parent
rows = json.loads((here/'publication-inventory.json').read_text())
components = json.loads((workspace/'mainline-source/android17/component-revisions.json').read_text())
receipts = []
for row in rows:
    remotes = [line.split()[0] for line in row['remotes'].splitlines()
               if 'github.com/Wtf-OS/' in line and line.endswith('(push)')]
    if not remotes:
        continue
    assert len(set(remotes)) == 1
    location = row['path']
    if os.name == 'nt':
        location = '\\\\wsl.localhost\\Debian' + location.replace('/', '\\')
    helper = '!gh auth git-credential' if os.name == 'nt' else '!"/mnt/c/Program Files/GitHub CLI/gh.exe" auth git-credential'
    git = ['git', '-c', 'credential.helper=', '-c',
           'credential.helper='+helper, '-C', location]
    def run(*args):
        return subprocess.check_output(git+list(args), text=True, timeout=180).strip()
    head = run('rev-parse', 'HEAD')
    assert run('branch', '--show-current') == 'lineage-24.0-mainline'
    if head != row['head']:
        run('push', remotes[0], 'HEAD:refs/heads/lineage-24.0-mainline')
    remote = run('ls-remote', remotes[0], 'refs/heads/lineage-24.0-mainline').split()[0]
    assert remote == head, (row['path'], head, remote)
    print(row['path'], head, 'remote verified', flush=True)
    receipts.append(dict(path=row['path'], commit=head, verified=True))
    for component in components:
        if component['path'] == row['path']:
            component['commit'] = head
            component['verified'] = True
    (here/'publication-pushes.json').write_text(json.dumps(receipts, indent=2)+'\n')
(workspace/'mainline-source/android17/component-revisions.json').write_text(json.dumps(components, indent=2)+'\n')
