from pathlib import Path
import json,subprocess,shutil,xml.etree.ElementTree as ET
workspace=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey'); source=workspace/'mainline-source'; a17=source/'android17'; a17.mkdir(exist_ok=True)
git=['git','-c','core.autocrlf=false','-c','core.fileMode=false']
def g(p,*args):return subprocess.check_output([*git,'-C',str(p),*args],text=True).strip()
branch=g(source,'branch','--show-current')
if branch!='lineage-24.0-mainline':subprocess.run([*git,'-C',str(source),'switch','-c','lineage-24.0-mainline'],check=True)
root=Path('/home/debian/osprey-port/lineage')
rows=json.loads((workspace/'android17-port/published-components.json').read_text());assert all(x['verified'] for x in rows)
for x in rows:x.pop('output',None);x.pop('ok',None);x['branch']='lineage-24.0-mainline'
patches=[]
for path in ['build/soong','external/XMP-Toolkit-SDK','external/google-highway','external/skia','external/swiftshader']:
 p=root/path; base=g(p,'rev-parse','refs/remotes/m/lineage-24.0');head=g(p,'rev-parse','HEAD')
 commits=g(p,'rev-list','--reverse',base+'..HEAD').splitlines();assert commits,path
 d=a17/'patches'/path.replace('/','_');d.mkdir(parents=True,exist_ok=True)
 files=[]
 for n,c in enumerate(commits,1):
  f=d/f'{n:02d}-{c[:12]}.patch';f.write_bytes(subprocess.check_output([*git,'-C',str(p),'format-patch','-1',c,'--stdout']));files.append(str(f.relative_to(a17)))
 patches.append({'path':path,'base_commit':base,'commit':head,'patches':files,'publication':'patches-only'})
(a17/'patch-components.json').write_text(json.dumps(patches,indent=2)+'\n')
(a17/'component-revisions.json').write_text(json.dumps(rows,indent=2)+'\n')
shutil.copy2('/home/debian/osprey-port/mainline-a16-out/.config',a17/'kernel.config')
for name in ['README.md','build.sh','build-navigation.sh','build-v6-system.sh','package.py','package-network-v5.py','replay-results.json','replay-plan.json']:
 shutil.copy2(workspace/'android17-port'/name,a17/name)
for folder,names in {
 'modem':['README.md','v7-manifest.json','radio-manifest.json','build-probe.py','build-radio.sh','package.py'],
 'sensors':['README.md','manifest.json','prepare-v5.py','prepare-install.py','build-hal.sh','build-probe.sh','build-suspend.sh','build-display-icc.sh','compass-overlay.dts','display-icc-overlay.dts','sensorhub-overlay.dts','trace-display-clock.sh'],
}.items():
 (a17/folder).mkdir(exist_ok=True)
 for name in names:
  p=workspace/'android17-port'/folder/name
  if p.exists():shutil.copy2(p,a17/folder/name)
# Record only source and verification facts, not personal device/network logs.
(a17/'sensors'/'display-validation.md').write_text('''# Osprey INX display verification

DSI commands retuned the 28nm PLL during video output. Removing the repeated
link-rate request in xfer_prepare leaves power-on clock programming intact.
Five isolated brightness updates produced zero DSI/MDSS set_rate events.
The user confirmed that slider changes and Power wake no longer flicker or
shift the image. Android completed boot and charging resumed. Long-term
stress testing has not been performed. HS brightness and continuous-clock
probes were reverted. The short passing check does not prove all panel issues
are resolved on every hardware variant.
''')
manifest=ET.fromstring(subprocess.check_output(['/home/debian/bin/repo','manifest','-r'],cwd=root))
by_path={x.get('path',x.get('name')):x for x in manifest.findall('project')}
for x in patches:by_path[x['path']].set('revision',x['base_commit'])
# A full pinned manifest for the checked-out Android sources; kernel/libcamera
# remain separate inputs listed in component-revisions.json.
remote=ET.SubElement(manifest,'remote',{'name':'wtfos-a17','fetch':'https://github.com/Wtf-OS/'})
for x in rows:
 if x['project'] not in by_path:continue
 project=by_path[x['project']];project.set('name',x['repository'].split('/')[1]);project.set('remote','wtfos-a17');project.set('revision',x['commit'])
ET.indent(manifest);ET.ElementTree(manifest).write(a17/'pinned-manifest.xml',encoding='utf-8',xml_declaration=True)
print('Checkpoint prepared:',len(rows),'published components,',len(patches),'patch-only dependencies',flush=True)