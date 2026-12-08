import concurrent.futures
import json
import os
import pathlib
import shutil
import subprocess

ROOT = pathlib.Path('/home/debian/osprey-port/lineage')
STAGE = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
SAVE = STAGE / 'android16-backup-before17/source-state'
REPO = pathlib.Path('/home/debian/bin/repo')


def run(args, cwd=ROOT):
    return subprocess.check_output(args, cwd=cwd)


def inspect(path):
    cwd = ROOT / path
    head = run(['git', 'rev-parse', 'HEAD'], cwd).decode().strip()
    status = run(['git', '-c', 'core.fileMode=false', 'status', '--porcelain', '-z'], cwd)
    branch = run(['git', 'branch', '--show-current'], cwd).decode().strip()
    ref = 'refs/heads/archive/android16-before17'
    existing = subprocess.run(['git', 'rev-parse', '--verify', ref], cwd=cwd,
                              capture_output=True, text=True)
    if existing.returncode:
        subprocess.run(['git', 'update-ref', ref, head], cwd=cwd, check=True)
    else:
        assert existing.stdout.strip() == head, f'Archive conflict: {path}'
    if status:
        dest = SAVE / path
        dest.mkdir(parents=True, exist_ok=True)
        (dest / 'working.patch').write_bytes(run(['git', 'diff', '--binary', 'HEAD'], cwd))
        (dest / 'untracked.bin').write_bytes(run(['git', 'ls-files', '--others', '--exclude-standard', '-z'], cwd))
    return dict(path=path, head=head, branch=branch, dirty=bool(status),
                status=status.decode(errors='replace').replace('\0', '\n'))


assert ROOT.resolve() == ROOT and REPO.is_file()
assert not (SAVE / 'projects.json').exists(), 'Snapshot already exists; inspect it before rerunning'
SAVE.mkdir(parents=True, exist_ok=True)
(SAVE / 'manifest-android16.xml').write_bytes(run([str(REPO), 'manifest', '-r']))
shutil.copytree(ROOT / '.repo/local_manifests', SAVE / 'local_manifests')
paths = run([str(REPO), 'list', '-p']).decode().splitlines()
with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:
    rows = list(pool.map(inspect, paths))
(SAVE / 'projects.json').write_text(json.dumps(rows, indent=2) + '\n')

plan = {}
patches = STAGE / 'android17-port/patches'
patches.mkdir(exist_ok=True)
for item in json.loads((STAGE / 'mainline-source/component-revisions.json').read_text()):
    path = item['path']
    cwd = ROOT / path
    if path.startswith('device/'):
        continue  # Preserve the complete A16 device integration as our starting tree.
    commits = run(['git', 'rev-list', '--reverse', 'refs/remotes/m/lineage-23.2..HEAD'], cwd).decode().splitlines()
    plan[path] = commits
    for commit in commits:
        (patches / (path.replace('/', '_') + '-' + commit[:10] + '.patch')).write_bytes(
            run(['git', 'format-patch', '-1', commit, '--stdout'], cwd))
(STAGE / 'android17-port/replay-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
print('Saved', len(rows), 'project revisions; dirty:', sum(row['dirty'] for row in rows), flush=True)
for row in rows:
    if row['dirty']:
        print(row['path'], row['status'], flush=True)
print('Exported', sum(map(len, plan.values())), 'A16 commits for A17 review.', flush=True)
