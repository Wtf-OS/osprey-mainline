"""Read the Android 17 publication repositories without dumping whole-tree status."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
import subprocess

here = Path(__file__).resolve().parent
workspace = here.parent.parent
old = json.loads((here.parent/'git-inventory.json').read_text())
paths = {row['path'] for row in old if row.get('branch') == 'lineage-24.0-mainline'}
paths.update(row['path'] for row in json.loads((workspace/'mainline-source/android17/component-revisions.json').read_text()))
base = Path.home()/'osprey-port'
paths.update(str(base/p) for p in ('libcamera-osprey', 'lineage/hardware/sony/timekeep', 'lineage/packages/apps/Camera2'))

def inspect(path):
    git = ['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false', '-C', path]
    def run(*args):
        return subprocess.check_output(git+list(args), text=True, timeout=120).strip()
    changes = run('diff', '--ignore-cr-at-eol', '--numstat')
    untracked = run('ls-files', '--others', '--exclude-standard')
    return dict(path=path, branch=run('branch', '--show-current'), head=run('rev-parse', 'HEAD'),
                remotes=run('remote', '-v'), changes=changes.splitlines(),
                untracked=untracked.splitlines(), last=run('log', '-1', '--oneline'))

with ThreadPoolExecutor(max_workers=4) as pool:
    rows = list(pool.map(inspect, sorted(paths)))
(here/'publication-inventory.json').write_text(json.dumps(rows, indent=2)+'\n')
for row in rows:
    if row['changes'] or row['untracked']:
        print(row['path'], row['branch'], flush=True)
        print('\n'.join(row['changes']), flush=True)
        print('UNTRACKED', '\n'.join(row['untracked'][:35]), 'TOTAL', len(row['untracked']), flush=True)
