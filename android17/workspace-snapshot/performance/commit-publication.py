"""Commit the reviewed Android 17 paths; leave experiments and backups unstaged."""
from pathlib import Path
import json
import subprocess

here = Path(__file__).resolve().parent
rows = json.loads((here/'publication-inventory.json').read_text())
branch = 'lineage-24.0-mainline'
receipts = []
subjects = {
    'libcamera-osprey': 'fix(camera): stabilize autofocus, capture and ARM64 workers',
    'msm8916-common': 'feat(osprey): retain mainline hardware and enforcing policy',
    'osprey': 'fix(osprey): integrate TimeKeep and USB state reporting',
    'mesa3d': 'fix(egl): retain Android buffer presentation fences',
    'minigbm': 'fix(msm): preserve camera buffer allocation flags',
    'av': 'fix(media): validate JPEG buffers and retain fast encoding',
    'base': 'fix(usb): detect configfs-only gadget controllers',
    'native': 'fix(sensors): stabilize orientation updates',
    'interfaces': 'fix(camera): preserve metadata in HAL conversion',
    'core': 'fix(usb): use FunctionFS for MTP and PTP',
    'timekeep': 'fix(selinux): align TimeKeep domains with Android 17',
    'Camera2': 'fix(camera): stabilize recording, snapshots and autofocus',
}

for row in rows:
    root = Path(row['path'])
    changed = [line.split('\t', 2)[2] for line in row['changes']]
    added = [p for p in row['untracked'] if '.before-' not in p and not p.endswith('.orig')
             and p not in ('mainline-boot/boot-mainline.img', 'mainline-boot/kernel-artifacts.json')]
    selected = changed + added
    if not selected:
        continue
    git = ['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false', '-C', str(root)]
    def run(*args):
        return subprocess.check_output(git + list(args), text=True).strip()
    assert run('rev-parse', 'HEAD') == row['head'], 'Repository moved: ' + str(root)
    assert not run('diff', '--cached', '--name-only'), 'Existing staged work: ' + str(root)
    if root.name in ('timekeep', 'Camera2'):
        run('switch', '-c', branch)
    else:
        assert run('branch', '--show-current') == branch
    # Keep the commit independent of Windows newline conversions.
    for relative in selected:
        path = root/relative
        if path.is_file() and not path.is_symlink():
            data = path.read_bytes()
            if b'\0' not in data:
                try:
                    data.decode('utf-8')
                except UnicodeDecodeError:
                    continue
                if b'\r\n' in data:
                    path.write_bytes(data.replace(b'\r\n', b'\n'))
    groups = [(subjects.get(root.name), selected)]
    if root.name == 'linux-mainline-osprey':
        usb = [p for p in selected if p.startswith('drivers/usb/')]
        camera = [p for p in selected if p.startswith(('drivers/media/', 'drivers/gpu/'))]
        hardware = [p for p in selected if p not in usb + camera]
        groups = [('fix(usb): preserve active gadget across autosuspend', usb),
                  ('fix(osprey): stabilize camera buffers and encoding', camera),
                  ('feat(osprey): retain mainline power, audio and backlight', hardware)]
    for subject, paths in groups:
        assert subject and paths
        run('add', '--', *paths)
        actual = set(run('diff', '--cached', '--name-only').splitlines())
        assert actual == set(paths), (root, actual, paths)
        run('commit', '-m', subject)
        head = run('rev-parse', 'HEAD')
        print(str(root), head, subject, flush=True)
        receipts.append(dict(path=str(root), base_commit=row['head'], commit=head,
                             subject=subject, files=paths))
        (here/'publication-commits.json').write_text(json.dumps(receipts, indent=2)+'\n')
