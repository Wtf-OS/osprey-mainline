import hashlib
import json
import os
from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
saved = stage / 'android15-backup-before16/source-state'
source = stage / 'mainline-source'
rows = json.loads((saved / 'projects.json').read_text())
work = Path('/home/debian/osprey-port/publication-android15')
work.mkdir(exist_ok=True)

def git(path, *args, output=False):
    command = ['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false', '-C', str(path), *args]
    if output:
        return subprocess.check_output(command).decode().strip()
    subprocess.run(command, check=True)

published = []
active = {
    'frameworks/native': ('android_frameworks_native', 'fix(mainline): honor composition pixel format'),
    'frameworks/av': ('android_frameworks_av', 'fix(mainline): allow mediaextractor memfd syscalls'),
}
archive = source / 'compat/android15'
archive.mkdir(parents=True, exist_ok=True)
inventory = []
for row in rows:
    if not row['dirty']:
        continue
    patch = saved / row['path'] / 'working.patch'
    data = patch.read_bytes()
    item = dict(path=row['path'], base=row['head'], patch_sha256=hashlib.sha256(data).hexdigest())
    if row['path'] in active:
        name, message = active[row['path']]
        repo = root / row['path']
        dest = work / row['path'].replace('/', '_')
        branch = 'lineage-22.1-mainline'
        if not dest.exists():
            existing = git(repo, 'branch', '--list', branch, output=True)
            if not existing:
                git(repo, 'branch', branch, row['head'])
            git(repo, 'worktree', 'add', str(dest), branch)
            assert git(dest, 'rev-parse', 'HEAD', output=True) == row['head']
            git(dest, 'apply', '--index', str(patch))
            git(dest, 'diff', '--cached', '--check')
            git(dest, 'commit', '-m', message)
        item['commit'] = git(dest, 'rev-parse', 'HEAD', output=True)
        item['repository'] = 'Wtf-OS/' + name
        item['worktree'] = str(dest)
        item['disposition'] = 'mainline-component-commit'
        published.append(item)
    elif data:
        # Preserve source changes, excluding opaque modified proprietary/prebuilt binaries.
        parts = [b'diff --git ' + part for part in data.split(b'diff --git ')[1:]]
        text = b''.join(part for part in parts if b'GIT binary patch' not in part)
        if text:
            target = archive / (row['path'].replace('/', '_') + '.patch')
            target.write_bytes(text)
            item['patch'] = str(target.relative_to(source))
        item['disposition'] = ('mainline-fallback-patch' if row['path'] == 'external/swiftshader'
                               else 'android15-only-review-before-reuse')
        if len(text) != len(data):
            item['binary_changes'] = 'preserved in local source-state and Git stash; not published'
    else:
        item['disposition'] = 'untracked-backups-or-mode-noise; no source patch'
    inventory.append(item)

(archive / 'inventory.json').write_text(json.dumps(inventory, indent=2) + '\n')
(archive / 'README.md').write_text('''# Android 15 source reconciliation

These are source patches found outside the published component commits before
the Android 16 migration. `inventory.json` records the exact base revision and
the original patch hash. Apply only after reviewing the patch against that base.

SurfaceFlinger composition format and mediaextractor memfd changes are committed
directly in their component repositories on `lineage-22.1-mainline`.
The SwiftShader BGRA fallback patch remains here as a source input.

The other patches are an Android 15 archive, not defaults for Android 16:
renameat fallback and reduced dm-verity options target kernel 3.10; the DNS error
bypass and GPU-memory BPF disabling need review; the standalone netbpfload target
was a diagnostic build. Dialer/ThemePicker/SDK patches preserve build fixes and
branding. The USB catch-all is not carried to Android 16 automatically.

Modified binary blobs and tool replacements, untracked backups, Python caches,
and test helpers remain in the local source-state backup and protected Git
stashes. They are not published or silently applied to the new checkout.
''')
git(source, 'add', 'compat/android15')
git(source, 'diff', '--cached', '--check', '--', 'compat/android15/README.md', 'compat/android15/inventory.json')
git(source, 'commit', '-m', 'docs(mainline): account for unpublished Android 15 source patches')
(stage / 'mainline-probe/reconciled-android15.json').write_text(json.dumps(published, indent=2) + '\n')
print(json.dumps(published, indent=2), flush=True)
