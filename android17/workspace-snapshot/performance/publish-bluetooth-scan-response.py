"""Archive the checked Bluetooth source change without creating a new fork."""
from pathlib import Path
import json
import subprocess

workspace = Path(__file__).resolve().parent.parent.parent
source = workspace/'mainline-source'
docs = workspace/'manifest-docs'
root = Path.home()/'osprey-port/lineage/packages/modules/Bluetooth'
branch = 'lineage-24.0-mainline'
base = 'f2d29ab2d80ea179285cd818b756b44234d2bbb4'
def git(path, *args):
    return subprocess.check_output(['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false',
        '-c', 'credential.helper=', '-c',
        'credential.helper=!"/mnt/c/Program Files/GitHub CLI/gh.exe" auth git-credential',
        '-C', str(path), *args], text=True, timeout=120).strip()
assert git(root, 'rev-parse', 'HEAD') == base
assert not git(root, 'diff', '--cached', '--name-only')
git(root, 'switch', '-c', branch)
file = 'android/app/src/com/android/bluetooth/le_scan/ScanController.java'
git(root, 'add', '--', file)
git(root, 'commit', '-m', 'fix(ble): deliver legacy advertising updates')
head = git(root, 'rev-parse', 'HEAD')
relative = 'patches/packages_modules_Bluetooth/01-'+head[:12]+'.patch'
patch = source/'android17'/relative
patch.parent.mkdir(exist_ok=True)
patch.write_text(git(root, 'format-patch', '--stdout', base+'..'+head)+'\n')
metadata = source/'android17/patch-components.json'
queues = json.loads(metadata.read_text())
assert not any(q['path'] == 'packages/modules/Bluetooth' for q in queues)
queues.append(dict(path='packages/modules/Bluetooth', base_commit=base, commit=head,
                   patches=[relative], publication='patches-only'))
metadata.write_text(json.dumps(queues, indent=2)+'\n')
for path in [source/'android17/README.md', source/'android17/BUILDING.md', docs/'README.md']:
    path.write_text(path.read_text().replace('seven patch-only', 'eight patch-only')
                   .replace('seven paths', 'eight paths').replace('seven patch queues', 'eight patch queues')
                   .replace('seven dependency patch queues', 'eight dependency patch queues'))
readme = source/'android17/README.md'
readme.write_text(readme.read_text().replace('SwiftShader, Camera2 and TimeKeep changes.',
    'SwiftShader, Camera2, TimeKeep and Bluetooth scan changes.'))
variants = docs/'variants.json'
data = json.loads(variants.read_text())
variant = next(v for v in data['variants'] if v['id'] == 'a17-mainline')
assert 'packages/modules/Bluetooth' not in variant['patch_only_dependencies']
variant['patch_only_dependencies'].append('packages/modules/Bluetooth')
variants.write_text(json.dumps(data, indent=2)+'\n')
assert (source/'android17/package.py').read_bytes() == (workspace/'android17-port/package.py').read_bytes()
for path, remote, files, message in [
    (source, 'wtfos', ['android17/BLUETOOTH.md', 'android17/README.md', 'android17/BUILDING.md',
      'android17/package.py', 'android17/patch-components.json', 'android17/'+relative],
      'fix(a17): retain legacy Bluetooth scan fallback'),
    (docs, 'origin', ['README.md', 'variants.json'], 'docs(a17): declare Bluetooth patch dependency')]:
    assert git(path, 'branch', '--show-current') == branch
    assert not git(path, 'diff', '--cached', '--name-only')
    git(path, 'add', '--', *files)
    assert set(git(path, 'diff', '--cached', '--name-only').splitlines()) == set(files)
    git(path, 'commit', '-m', message)
    commit = git(path, 'rev-parse', 'HEAD')
    git(path, 'push', remote, 'HEAD:refs/heads/'+branch)
    assert git(path, 'ls-remote', remote, 'refs/heads/'+branch).split()[0] == commit
    print(path.name, commit, 'published and verified', flush=True)
