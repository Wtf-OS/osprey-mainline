from pathlib import Path
import subprocess, os
root=Path('/home/debian/osprey-port/lineage/kernel/motorola/msm8916')
helper='!"/mnt/c/Program Files/Git/mingw64/bin/git-credential-manager.exe"'
env=dict(os.environ,GCM_INTERACTIVE='never',GIT_TERMINAL_PROMPT='0')
subprocess.run(['git','switch','-c','lineage-22.1-wtfos'],cwd=root,check=True)
commits=[
 (['arch/arm/configs/osprey_defconfig'],'build(osprey): enable Android bring-up options','Enable config diagnostics, blkio task profiles and dm-verity.\nVerification still depends on device mount configuration.'),
 (['include/uapi/linux/if_addr.h','net/ipv4/devinet.c','net/ipv6/addrconf.c'],'fix(netlink): report extended address flags','Expose output IFA_FLAGS u32 for modern network clients.\nThis does not backport all flag-setting semantics.'),
 (['scripts/xz_wrap.sh'],'fix(build): handle empty ARM xz options','Avoid a leading comma for empty LZMA2OPTS. Retain the\nlegacy compression path with the ARM BCJ filter disabled.'),
 (['drivers/staging/prima/CORE/SME/src/csr/csrUtil.c'],'fix(wifi): allow optional non-PMF association','Allow non-PMF association only when it is optional and the\nstation does not enable it. Preserve AP-required PMF checks.')]
for paths,subject,body in commits:
 subprocess.run(['git','diff','--check','--',*paths],cwd=root,check=True)
 subprocess.run(['git','commit','--only','-m',subject,'-m',body,'--',*paths],cwd=root,check=True)
push=['git','-c','credential.helper=','-c','credential.helper='+helper,'push','wtfos']
subprocess.run([*push,'HEAD:refs/heads/lineage-22.1-wtfos'],cwd=root,env=env,check=True)
subprocess.run(['git','switch','-c','experimental/osprey-usb-f2fs'],cwd=root,check=True)
subprocess.run(['git','commit','--only','-m','chore(kernel): checkpoint USB and F2FS experiments',
 '-m','Preserve existing experiments without claiming stable behavior.\nUSB cancel callback prototype and lifetime require correction.\nF2FS uses an arbitrary NID floor and repeated collision retries.',
 '--','drivers/usb/gadget/f_fs.c','fs/f2fs/namei.c','fs/f2fs/node.c'],cwd=root,check=True)
subprocess.run([*push,'HEAD:refs/heads/experimental/osprey-usb-f2fs'],cwd=root,env=env,check=True)
subprocess.run(['git','status','--short'],cwd=root,check=True)
