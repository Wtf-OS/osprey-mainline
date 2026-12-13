from pathlib import Path
import json, shutil, subprocess
root=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
stage=root/'mainline-probe'; source=root/'mainline-source'; kernel=Path('/home/debian/osprey-port/linux-mainline-osprey')
def git(repo,*args):
    return subprocess.check_output(['git','-c','core.fileMode=false','-C',str(repo),*args],text=True).strip()
assert git(kernel,'branch','--show-current')=='lineage-22.1-mainline'
files=['arch/arm64/configs/osprey-android-netd.config','net/netfilter/Kconfig','net/netfilter/Makefile','net/netfilter/xt_quota2.c','net/netfilter/xt_quota2-origin.json','include/linux/netfilter/xt_quota2.h','net/xfrm/xfrm_user.c','net/xfrm/xfrm_state.c']
git(kernel,'add','--',*files)
git(kernel,'commit','-m','fix(mainline): support quota alerts and ARM32 IPsec',
    '-m','Import xt_quota2 from Android Common caf46ff7514c908829071c455c887fca6aa5c143.\nBackport upstream 355fbcbdc2539cca7890b0d0914d4ce0f985ad74: require the XFRM translator only for u64 alignment mismatch.\nVerified on osprey: quota exhausted with Netlink alert, global alert API succeeds, SPI allocation/deletion succeeds.')
sha=git(kernel,'rev-parse','HEAD')
items=json.loads((stage/'mainline-commits.json').read_text())
items.append({'path':str(kernel),'branch':'lineage-22.1-mainline','commit':sha,'subject':git(kernel,'log','-1','--format=%s')})
(stage/'mainline-commits.json').write_text(json.dumps(items,indent=2)+'\n')
shutil.copyfile(stage/'package-permanent.py',source/'package-permanent.py')
shutil.copyfile(root/'strict-runtime/mount.sh',source/'strict-runtime/mount.sh')
heads=json.loads((source/'component-revisions.json').read_text())
for item in heads:
    if item['path']==str(kernel): item['commit']=sha
(source/'component-revisions.json').write_text(json.dumps(heads,indent=2)+'\n')
readme=(source/'README.md').read_text().replace('through v57','through v58')
readme=readme.replace('xt_policy/xt_u32 modules now load before netd.','xt_policy/xt_u32/xt_quota2 modules now load before netd.')
readme=readme.replace('The v57 package','The v58 package')
readme=readme.replace('Global quota alerts (xt_quota2) and XFRM/IPsec still report errors; quota limits\nand VPN have not been validated. SELinux remains permissive.',
'''Quota verification: the counter reached zero and emitted a Netlink alert;
bandwidthSetGlobalAlert succeeds. XFRM initializes and Android netd allocates
and deletes SPI state from 32-bit userspace. No VPN peer/tunnel was tested.
SELinux remains permissive.''')
(source/'README.md').write_text(readme)
git(source,'add','--','package-permanent.py','strict-runtime/mount.sh','component-revisions.json','README.md')
git(source,'commit','-m','fix(mainline): package verified quota and IPsec support')
git(stage,'add','--','package-permanent.py','mainline-commits.json')
git(stage,'commit','-m','fix(mainline): record quota and IPsec verification')
(root/'mainline-review/quota-ipsec.patch').write_text(git(kernel,'show','--format=fuller','--stat','--patch','HEAD')+'\n')
print('Kernel',sha,'\nSource',git(source,'rev-parse','HEAD'),flush=True)
