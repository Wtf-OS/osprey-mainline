from pathlib import Path
import os, subprocess
r = Path('/home/debian/osprey-port/linux-mainline-osprey')
o = Path('/home/debian/osprey-port/mainline-probe-out')
s = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/strict-runtime')
c = Path('/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r530567/bin')
b = Path('/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin')
assert 'CONFIG_XFRM=y' in (o/'.config').read_text()
for option in ['NETFILTER_XT_MATCH_POLICY', 'NETFILTER_XT_MATCH_U32']:
    subprocess.run([str(r/'scripts/config'), '--file', str(o/'.config'), '--module', option], check=True)
(r/'arch/arm64/configs/osprey-android-netd.config').write_text('CONFIG_NETFILTER_XT_MATCH_POLICY=m\nCONFIG_NETFILTER_XT_MATCH_U32=m\n')
env = dict(os.environ, PATH=str(c)+':'+os.environ['PATH'])
# The checkpoint commit changed the Git suffix, not the running kernel ABI.
args = ['make', f'O={o}', 'ARCH=arm64', 'LLVM=1', 'KERNELRELEASE=7.0.0-osprey-mainline-probe-gea3a5c52f8f6-dirty', f'LEX={b}/flex', f'YACC={b}/bison', f'M4={b}/m4']
with (s/'build-netfilter.log').open('w') as log:
    for targets in [['olddefconfig'], ['-j8', 'net/netfilter/xt_policy.ko', 'net/netfilter/xt_u32.ko']]:
        subprocess.run(args+targets, cwd=r, env=env, stdout=log, stderr=subprocess.STDOUT, check=True)
for name in ['xt_policy', 'xt_u32']:
    subprocess.run([str(c/'llvm-strip'), '--strip-debug', '-o', str(s/(name+'.ko')), str(o/'net/netfilter'/(name+'.ko'))], check=True)
print('Built netd policy/u32 modules', flush=True)
