import json
import pathlib
import subprocess

ROOT = pathlib.Path('/home/debian/osprey-port/lineage')
STAGE = pathlib.Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port')
PLAN = json.loads((STAGE / 'replay-plan.json').read_text())
RESULTS = STAGE / 'replay-results.json'
results = json.loads(RESULTS.read_text()) if RESULTS.exists() else []


def git(path, *args):
    return subprocess.run(['git', '-C', str(ROOT / path), *args], capture_output=True, text=True)


for path in ['device/motorola/osprey', 'device/motorola/msm8916-common', *PLAN]:
    branch = git(path, 'branch', '--show-current').stdout.strip()
    if branch != 'lineage-24.0-mainline':
        assert not git(path, 'diff', '--name-only', 'HEAD').stdout.strip(), path
        created = git(path, 'switch', '-c', 'lineage-24.0-mainline')
        assert created.returncode == 0, created.stderr
    for commit in PLAN.get(path, []):
        if any(row['path'] == path and row['source'] == commit for row in results):
            continue
        picked = git(path, 'cherry-pick', '-x', commit)
        status = 'applied'
        if picked.returncode:
            conflicts = git(path, 'diff', '--name-only', '--diff-filter=U').stdout.strip()
            staged = git(path, 'diff', '--cached', '--name-only').stdout.strip()
            if not conflicts and not staged and git(path, 'rev-parse', '--verify', 'CHERRY_PICK_HEAD').returncode == 0:
                assert git(path, 'cherry-pick', '--skip').returncode == 0
                status = 'already-upstream'
            else:
                print('Manual review required:', path, commit, picked.stderr, picked.stdout, flush=True)
                raise SystemExit(1)
        row = dict(path=path, source=commit, status=status,
                   head=git(path, 'rev-parse', 'HEAD').stdout.strip())
        results.append(row)
        RESULTS.write_text(json.dumps(results, indent=2) + '\n')
        print(path, commit[:10], status, row['head'][:10], flush=True)
print('A17 patch transfer complete.', flush=True)
