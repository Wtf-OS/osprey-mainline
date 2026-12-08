"""Publish the BLE declaration and pin its device-tree revision."""
from pathlib import Path
import json
import subprocess
import xml.etree.ElementTree as ET

workspace = Path(__file__).resolve().parent.parent.parent
common = Path.home()/'osprey-port/lineage/device/motorola/msm8916-common'
source = workspace/'mainline-source'
docs = workspace/'manifest-docs'
branch = 'lineage-24.0-mainline'

def git(root, *args):
    return subprocess.check_output(['git', '-c', 'core.autocrlf=false', '-c', 'core.fileMode=false',
        '-c', 'credential.helper=', '-c',
        'credential.helper=!"/mnt/c/Program Files/GitHub CLI/gh.exe" auth git-credential',
        '-C', str(root), *args], text=True, timeout=120).strip()

def commit_push(root, remote, paths, subject):
    assert git(root, 'branch', '--show-current') == branch
    assert not git(root, 'diff', '--cached', '--name-only'), 'Existing staged changes'
    git(root, 'add', '--', *paths)
    assert set(git(root, 'diff', '--cached', '--name-only').splitlines()) == set(paths)
    git(root, 'commit', '-m', subject)
    head = git(root, 'rev-parse', 'HEAD')
    git(root, 'push', remote, 'HEAD:refs/heads/'+branch)
    assert git(root, 'ls-remote', remote, 'refs/heads/'+branch).split()[0] == head
    print(root.name, head, 'published and verified', flush=True)
    return head

head = commit_push(common, 'wtfos', ['mainline.mk'], 'fix(bluetooth): declare BLE support on mainline')
components_path = source/'android17/component-revisions.json'
components = json.loads(components_path.read_text())
component = next(c for c in components if c['project'] == 'device/motorola/msm8916-common')
component['commit'] = head
component['verified'] = True
components_path.write_text(json.dumps(components, indent=2)+'\n')
for path in (source/'android17/pinned-manifest.xml', docs/'a17.xml'):
    tree = ET.parse(path)
    project = next(p for p in tree.getroot().findall('project') if p.get('path') == component['project'])
    assert project.get('remote') == 'wtfos-a17'
    project.set('revision', head)
    ET.indent(tree, space='  ')
    tree.write(path, encoding='utf-8', xml_declaration=True)
assert (source/'android17/pinned-manifest.xml').read_bytes() == (docs/'a17.xml').read_bytes()
assert (source/'android17/package.py').read_bytes() == (workspace/'android17-port/package.py').read_bytes()
commit_push(source, 'wtfos', ['android17/package.py', 'android17/component-revisions.json',
    'android17/pinned-manifest.xml', 'android17/BLUETOOTH.md'], 'fix(a17): require BLE declaration in ROM packages')
commit_push(docs, 'origin', ['a17.xml'], 'chore(a17): pin BLE feature declaration')
