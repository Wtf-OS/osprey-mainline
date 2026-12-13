from pathlib import Path
import base64, json, os, subprocess, urllib.request, hashlib
r=Path('/home/debian/osprey-port/linux-mainline-osprey')
o=Path('/home/debian/osprey-port/mainline-probe-out')
s=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/strict-runtime')
c=Path('/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r530567/bin')
b=Path('/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin')
url='https://android.googlesource.com/kernel/common/+/'
data=urllib.request.urlopen(url+'refs/heads/android-mainline?format=JSON').read().decode()
revision=json.loads(data[data.index('{'):])['commit']
files=['net/netfilter/xt_quota2.c','include/linux/netfilter/xt_quota2.h']
records={}
for name in files:
    target=r/name
    content=base64.b64decode(urllib.request.urlopen(url+revision+'/'+name+'?format=TEXT').read())
    if target.exists(): assert target.read_bytes()==content, name
    else: target.write_bytes(content)
    records[name]=hashlib.sha256(content).hexdigest()
(r/'net/netfilter/xt_quota2-origin.json').write_text(json.dumps({'repository':'https://android.googlesource.com/kernel/common','commit':revision,'sha256':records},indent=2)+'\n')
kconfig=r/'net/netfilter/Kconfig'
text=kconfig.read_text()
if 'config NETFILTER_XT_MATCH_QUOTA2\n' not in text:
    text+='''
config NETFILTER_XT_MATCH_QUOTA2
	tristate "Android named quota match"
	depends on NETFILTER_XTABLES && PROC_FS

config NETFILTER_XT_MATCH_QUOTA2_LOG
	bool "Android quota netlink alerts"
	depends on NETFILTER_XT_MATCH_QUOTA2
'''
    kconfig.write_text(text)
makefile=r/'net/netfilter/Makefile'
text=makefile.read_text()
if 'obj-$(CONFIG_NETFILTER_XT_MATCH_QUOTA2)' not in text:
    makefile.write_text(text+'\nobj-$(CONFIG_NETFILTER_XT_MATCH_QUOTA2) += xt_quota2.o\n')
for name in ['NETFILTER_XT_MATCH_QUOTA2']:
    subprocess.run([str(r/'scripts/config'),'--file',str(o/'.config'),'--module',name],check=True)
subprocess.run([str(r/'scripts/config'),'--file',str(o/'.config'),'--enable','NETFILTER_XT_MATCH_QUOTA2_LOG'],check=True)
fragment=r/'arch/arm64/configs/osprey-android-netd.config'
text=fragment.read_text()
text=text.replace('CONFIG_XFRM_USER_COMPAT=m\n','')
for line in ['CONFIG_NETFILTER_XT_MATCH_QUOTA2=m','CONFIG_NETFILTER_XT_MATCH_QUOTA2_LOG=y']:
    if line+'\n' not in text: text+=line+'\n'
fragment.write_text(text)
# Upstream fix 355fbcbdc253: ARM32 and ARM64 share u64 alignment;
# only ABIs with an alignment mismatch need the XFRM translator.
for name in ['xfrm_user.c','xfrm_state.c']:
    path=r/'net/xfrm'/name
    text=path.read_text()
    old='if (in_compat_syscall()) {'
    new='if (IS_ENABLED(CONFIG_COMPAT_FOR_U64_ALIGNMENT) && in_compat_syscall()) {'
    assert text.count(old)==1 or text.count(new)==1, name
    path.write_text(text.replace(old,new))
env=dict(os.environ,PATH=str(c)+':'+os.environ['PATH'])
args=['make',f'O={o}','ARCH=arm64','LLVM=1','KALLSYMS_EXTRA_PASS=1','KERNELRELEASE=7.0.0-osprey-mainline-probe-gea3a5c52f8f6-dirty',f'LEX={b}/flex',f'YACC={b}/bison',f'M4={b}/m4']
with (s/'build-quota-ipsec.log').open('w') as log:
    for targets in [['olddefconfig'],['-j8','Image.gz','net/netfilter/xt_quota2.ko']]:
        subprocess.run(args+targets,cwd=r,env=env,stdout=log,stderr=subprocess.STDOUT,check=True)
for name,path in [('xt_quota2','net/netfilter')]:
    subprocess.run([str(c/'llvm-strip'),'--strip-debug','-o',str(s/(name+'.ko')),str(o/path/(name+'.ko'))],check=True)
print('Built kernel with upstream XFRM ABI fix and Android quota alerts '+revision,flush=True)
