from pathlib import Path
import json, shutil, subprocess
root = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage, source, review = [root/name for name in ['mainline-probe', 'mainline-source', 'mainline-review']]
kernel = Path('/home/debian/osprey-port/linux-mainline-osprey')
def git(repo, *args):
    return subprocess.check_output(['git','-c','core.fileMode=false','-C',str(repo),*args],text=True).strip()
assert git(kernel,'branch','--show-current') == 'lineage-22.1-mainline'
git(kernel,'add','--','arch/arm64/configs/osprey-android-netd.config')
git(kernel,'commit','-m','fix(mainline): enable netd policy and u32 matches')
for name in ['prepare-android.py','package-permanent.py']:
    shutil.copyfile(stage/name,source/name)
(source/'strict-runtime').mkdir(exist_ok=True)
shutil.copyfile(root/'strict-runtime/mount.sh',source/'strict-runtime/mount.sh')
heads=[]
for item in json.loads((stage/'mainline-branches.json').read_text()):
    heads.append({'path':item['path'],'branch':'lineage-22.1-mainline','commit':git(item['path'],'rev-parse','HEAD')})
(source/'component-revisions.json').write_text(json.dumps(heads,indent=2)+'\n')
items=json.loads((stage/'mainline-commits.json').read_text())
sha=git(kernel,'rev-parse','HEAD')
items.append({'path':str(kernel),'branch':'lineage-22.1-mainline','commit':sha,'subject':git(kernel,'log','-1','--format=%s')})
(stage/'mainline-commits.json').write_text(json.dumps(items,indent=2)+'\n')
readme=(source/'README.md').read_text().replace('through v56','through v57')
readme=readme.replace('The\nphone still runs the earlier binaries until a rebuild and deployment.\nThese source changes have not been build- or boot-verified yet.',
'''The rebuilt libraries and netd were deployed and survived a fresh boot on
osprey: boot_completed=1, Settings and Calculator launch, Wi-Fi has DHCP and
VALIDATED Internet. xt_policy/xt_u32 modules now load before netd.
The kernel module build must match the running kernel ABI and release string.
The v57 package requires strict-runtime binaries in the external staging area;
strict-runtime/mount.sh here is their source loader.
Global quota alerts (xt_quota2) and XFRM/IPsec still report errors; quota limits
and VPN have not been validated. SELinux remains permissive.''')
(source/'README.md').write_text(readme)
git(source,'add','--','prepare-android.py','package-permanent.py','strict-runtime/mount.sh','component-revisions.json','README.md')
git(source,'commit','-m','fix(mainline): deploy strict runtime before init')
git(stage,'add','--','prepare-android.py','package-permanent.py','mainline-commits.json')
git(stage,'commit','-m','fix(mainline): package verified strict runtime')
(review/'netd-kernel.patch').write_text(git(kernel,'show','--format=fuller','--stat','--patch','HEAD')+'\n')
(review/'curated-sources.patch').write_text(git(source,'show','--format=fuller','--stat','--patch','HEAD')+'\n')
(review/'curated-source-files.txt').write_text(git(source,'ls-files')+'\n')
print('Kernel:',sha,'\nClean source:',git(source,'rev-parse','HEAD'),flush=True)
