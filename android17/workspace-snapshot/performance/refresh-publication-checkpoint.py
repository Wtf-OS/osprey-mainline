"""Record published revisions and archive dependencies without new forks."""
from pathlib import Path
import json
import re
import shutil
import subprocess
import xml.etree.ElementTree as ET

workspace = Path(__file__).resolve().parent.parent.parent
source = workspace/'mainline-source/android17'
inventory = json.loads((workspace/'android17-port/performance/publication-inventory.json').read_text())
pushes = json.loads((workspace/'android17-port/performance/publication-pushes.json').read_text())
assert len(pushes) == 17, 'Finish and verify all existing repository pushes first'
components = json.loads((source/'component-revisions.json').read_text())
for push in pushes:
    existing = next((c for c in components if c['path'] == push['path']), None)
    if existing:
        existing['commit'] = push['commit']
        existing['verified'] = True
        continue
    row = next(r for r in inventory if r['path'] == push['path'])
    url = next(line.split()[1] for line in row['remotes'].splitlines()
               if 'github.com/Wtf-OS/' in line and line.endswith('(push)'))
    repository = url.split('github.com/')[1].removesuffix('.git')
    project = push['path'].split('/lineage/')[1]
    components.append(dict(path=push['path'], project=project, repository=repository,
                           commit=push['commit'], verified=True, branch='lineage-24.0-mainline'))
(source/'component-revisions.json').write_text(json.dumps(components, indent=2)+'\n')

patches = json.loads((source/'patch-components.json').read_text())
for project in ('hardware/sony/timekeep', 'packages/apps/Camera2'):
    row = next(r for r in inventory if r['path'].endswith('/lineage/'+project))
    git = ['git', '-C', row['path']]
    head = subprocess.check_output(git+['rev-parse', 'HEAD'], text=True).strip()
    assert head != row['head']
    relative = 'patches/'+project.replace('/', '_')+'/01-'+head[:12]+'.patch'
    target = source/relative
    target.parent.mkdir(exist_ok=True)
    target.write_bytes(subprocess.check_output(git+['format-patch', '--stdout', row['head']+'..'+head]))
    patches = [p for p in patches if p['path'] != project]
    patches.append(dict(path=project, base_commit=row['head'], commit=head,
                        patches=[relative], publication='patches-only'))
(source/'patch-components.json').write_text(json.dumps(patches, indent=2)+'\n')

manifest_path = workspace/'manifest-docs/a17.xml'
manifest = ET.parse(manifest_path)
root = manifest.getroot()
projects = {p.get('path'): p for p in root.findall('project')}
for component in components:
    if component['project'] in ('kernel/mainline', 'external/libcamera'):
        continue
    entry = projects[component['project']]
    entry.set('name', component['repository'].split('/', 1)[1])
    entry.set('remote', 'wtfos-a17')
    entry.set('revision', component['commit'])
    entry.set('upstream', 'refs/heads/lineage-24.0-mainline')
    entry.set('dest-branch', 'refs/heads/lineage-24.0-mainline')
if 'hardware/sony/timekeep' not in projects:
    p = next(p for p in patches if p['path'] == 'hardware/sony/timekeep')
    ET.SubElement(root, 'project', name='android_hardware_sony_timekeep',
                  path=p['path'], remote='lineage', revision=p['base_commit'],
                  upstream='refs/heads/lineage-23.2', **{'dest-branch':'refs/heads/lineage-23.2'})
ET.indent(manifest, space='  ')
manifest.write(manifest_path, encoding='utf-8', xml_declaration=True)
shutil.copyfile(manifest_path, source/'pinned-manifest.xml')

for name in ('build.sh', 'build-kernel.sh', 'prepare-kernel.py', 'package.py',
             'kernel.config', 'kernel-modules.json'):
    shutil.copyfile(workspace/'android17-port'/name, source/name)
# The build starts without generated artifacts from older probes.
(source/'package-receipt.json').write_text((workspace/'android17-port/package/manifest.json').read_text())
variants_path = workspace/'manifest-docs/variants.json'
variants = json.loads(variants_path.read_text())
variant = next(v for v in variants['variants'] if v['id'] == 'a17-mainline')
variant['patch_only_dependencies'] = [p['path'] for p in patches]
variants_path.write_text(json.dumps(variants, indent=2)+'\n')
print('Published components:', len(components), 'patch queues:', len(patches))
