import concurrent.futures
import json
import pathlib
import subprocess

ROOT = pathlib.Path('/home/debian/osprey-port/lineage')
SAVE = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android15-backup-before16/source-state')

def run(args, cwd=ROOT):
    return subprocess.run(args, cwd=cwd, check=True, stdout=subprocess.PIPE).stdout

def inspect(path):
    cwd = ROOT / path
    head = run(['git', 'rev-parse', 'HEAD'], cwd).decode().strip()
    status = run(['git', '-c', 'core.fileMode=false', 'status', '--porcelain', '-z'], cwd)
    branch = run(['git', 'branch', '--show-current'], cwd).decode().strip()
    run(['git', 'update-ref', 'refs/heads/archive/android15-before16', head], cwd)
    if status:
        dest = SAVE / path
        dest.mkdir(parents=True, exist_ok=True)
        (dest / 'status.bin').write_bytes(status)
        (dest / 'working.patch').write_bytes(run(['git', '-c', 'core.fileMode=false', 'diff', '--binary', 'HEAD'], cwd))
        untracked = run(['git', 'ls-files', '--others', '--exclude-standard', '-z'], cwd)
        (dest / 'untracked.bin').write_bytes(untracked)
    return dict(path=path, head=head, branch=branch, dirty=bool(status), status=status.decode(errors='replace').replace('\0', '\n'))

SAVE.mkdir(parents=True, exist_ok=True)
(SAVE / 'manifest-android15.xml').write_bytes(run(['repo', 'manifest', '-r']))
paths = run(['repo', 'list', '-p']).decode().splitlines()
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    rows = list(pool.map(inspect, paths))
(SAVE / 'projects.json').write_text(json.dumps(rows, indent=2))
for row in rows:
    if row['dirty']:
        print(row['path'], row['status'], flush=True)
print('Saved', len(rows), 'project HEADs; dirty:', sum(r['dirty'] for r in rows))
