"""Compile original TimeKeep and SELinux with the captured Android recipes."""
from pathlib import Path
import hashlib
import json
import os
import re
import shlex
import shutil
import subprocess
import zipfile

root = Path.home() / 'osprey-port/lineage'
work = Path.home() / 'osprey-port/timekeep-scoped'
source = root / 'hardware/sony/timekeep'
product = root / 'out/target/product/osprey/system/vendor'
commands = json.loads(Path(__file__).with_name('timekeep-recipes.json').read_text())
env = dict(os.environ, PATH=str(root / 'prebuilts/jdk/jdk21/linux-x86/bin') + ':' + os.environ['PATH'])
env['JAVA_TOOL_OPTIONS'] = '-Djava.library.path=' + str(root / 'out/host/linux-x86/lib64')

def run(args):
    print(str(args)[:180], flush=True)
    subprocess.run(args, cwd=root, env=env, check=True)

def command(text):
    run(['/bin/bash', '-c', text])

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

old_object = 'out/soong/.intermediates/system/core/toolbox/toolbox_vendor/android_vendor_arm_armv8-a_cortex-a53/obj/system/core/toolbox/getevent.o'
obj = work / 'timekeep.o'
compile_cmd = commands['compile'].replace(old_object, str(obj))
assert compile_cmd.count('system/core/toolbox/getevent.c') == 1
compile_cmd = compile_cmd.replace('system/core/toolbox/getevent.c', str(source / 'timekeep.c'))
assert '-target armv7a-linux-androideabi37' in compile_cmd
command(compile_cmd + ' -Isystem/core/libcutils/include -Isystem/logging/liblog/include')
libs = shlex.split(commands['link_libflags'])
retained = [p for p in libs if 'libclang_rt.builtins-' in p or p.endswith(('/libc.so', '/libm.so', '/libdl.so'))]
for name in ('libcutils.so', 'liblog.so'):
    candidates = (product / 'lib' / name, product.parent / 'lib' / name)
    path = next((p for p in candidates if p.is_file()), None)
    assert path is not None, name
    retained.append(str(path))
assert all((root / p).is_file() for p in retained)
rsp = work / 'timekeep.rsp'
rsp.write_text(' '.join(shlex.quote(p) for p in [str(obj)] + retained))
link = commands['link']
old_output = old_object.split('/obj/')[0] + '/unstripped/toolbox'
assert link.count('@' + old_output + '.rsp') == 1
binary = work / 'timekeep'
link = link.replace('@' + old_output + '.rsp', '@' + str(rsp)).replace(' -o ' + old_output, ' -o ' + str(binary))
command(link)
assert binary.read_bytes()[:5] == b'\x7fELF\x01'
readelf = subprocess.check_output(['readelf', '-d', str(binary)], text=True)
assert 'libcutils.so' in readelf and 'liblog.so' in readelf
(work / 'native-needed.txt').write_text(readelf)
(product / 'bin').mkdir(parents=True, exist_ok=True)
shutil.copy2(binary, product / 'bin/timekeep')
shutil.copy2(source / 'timekeep.rc', product / 'etc/init/timekeep.rc')

sdk = root / 'prebuilts/sdk/current/public/android.jar'
framework = root / 'out/soong/.intermediates/frameworks/base/framework-minus-apex/android_common/jarjar/turbine/framework.jar'
with zipfile.ZipFile(framework) as jar:
    assert 'android/os/SystemProperties.class' in jar.namelist()
java_dir = work / 'java'
run([str(root / 'out/host/linux-x86/bin/sysprop_java'), '--scope', 'internal',
     '--java-output-dir', str(java_dir), str(source / 'sysprop/TimeKeepProperties.sysprop')])
classes = work / 'classes'
classes.mkdir(exist_ok=True)
run([str(root / 'prebuilts/jdk/jdk21/linux-x86/bin/javac'), '-J-Xmx512m', '--release', '17',
     '-classpath', str(sdk) + ':' + str(framework), '-d', str(classes),
     str(source / 'src/com/sony/timekeep/TimeKeep.java'),
     str(java_dir / 'com/sony/timekeep/TimeKeepProperties.java')])
classes_jar = work / 'classes.jar'
with zipfile.ZipFile(classes_jar, 'w') as jar:
    for path in classes.rglob('*.class'):
        jar.write(path, path.relative_to(classes).as_posix())
dex_dir = work / 'dex'
dex_dir.mkdir(exist_ok=True)
# Cached D8 supports API 36; TimeKeep uses no newer bytecode or APIs.
run([str(root / 'out/host/linux-x86/bin/d8'), '--lib', str(sdk), '--min-api', '36',
     '--output', str(dex_dir), str(classes_jar)])
unsigned = work / 'TimeKeep-unsigned.apk'
run([str(root / 'out/host/linux-x86/bin/aapt2'), 'link', '-I', str(sdk),
     '--manifest', str(source / 'AndroidManifest.xml'), '--min-sdk-version', '37',
     '--target-sdk-version', '37', '-o', str(unsigned)])
with zipfile.ZipFile(unsigned, 'a') as apk:
    apk.write(dex_dir / 'classes.dex', 'classes.dex')
aligned = work / 'TimeKeep-aligned.apk'
run([str(root / 'out/host/linux-x86/bin/zipalign'), '-f', '4', str(unsigned), str(aligned)])
signed = work / 'TimeKeep.apk'
run([str(root / 'out/host/linux-x86/bin/signapk'),
     str(root / 'build/make/target/product/security/platform.x509.pem'),
     str(root / 'build/make/target/product/security/platform.pk8'), str(aligned), str(signed)])
with zipfile.ZipFile(signed) as apk:
    assert b'Lcom/sony/timekeep/TimeKeep;' in apk.read('classes.dex')
verify = [str(root / 'prebuilts/jdk/jdk21/linux-x86/bin/java'), '-jar',
          str(root / 'prebuilts/sdk/tools/linux/lib/apksigner.jar'), 'verify', '--print-certs']
certificate = re.compile(r'certificate SHA-256 digest: ([0-9a-f]{64})')
signed_cert = certificate.search(subprocess.check_output(verify + [str(signed)], cwd=root, text=True)).group(1)
settings = product.parent / 'system_ext/priv-app/Settings/Settings.apk'
platform_cert = certificate.search(subprocess.check_output(verify + [str(settings)], cwd=root, text=True)).group(1)
assert signed_cert == platform_cert, 'TimeKeep must receive platform seinfo'
(product / 'app/TimeKeep').mkdir(parents=True, exist_ok=True)
shutil.copy2(signed, product / 'app/TimeKeep/TimeKeep.apk')

newline = 'out/soong/.intermediates/system/sepolicy/vendor_sepolicy.conf/android_common/newline'
extras = ' '.join(str(p) + ' ' + newline for p in sorted((source / 'sepolicy/vendor').glob('*.te')))
conf = commands['vendor_conf']
marker = 'system/sepolicy/reqd_mask/roles_decl'
assert conf.count(marker) == 1 and len(extras.split()) == 8
if 'hardware/sony/timekeep/sepolicy/vendor/property.te' in conf:
    assert all(conf.count('hardware/sony/timekeep/sepolicy/vendor/' + p.name) == 1
               for p in (source / 'sepolicy/vendor').glob('*.te'))
    command(conf)
else:
    command(conf.replace(marker, extras + ' ' + marker))
command(commands['unversioned'])
command(commands['vendor_cil'])
assert ' -N ' not in commands['precompiled'], 'Final compilation must enforce neverallow rules'
command(commands['precompiled'])
base = root / 'out/soong/.intermediates/system/sepolicy'
for name in ('vendor_sepolicy.cil', 'precompiled_sepolicy'):
    shutil.copy2(base / name / 'android_common/osprey' / name, product / 'etc/selinux' / name)
for name in ('file_contexts', 'property_contexts', 'seapp_contexts'):
    target = product / 'etc/selinux' / ('vendor_' + name)
    addition = (source / 'sepolicy/vendor' / name).read_text().strip()
    text = target.read_text()
    lines = text.rstrip().splitlines()
    for line in addition.splitlines():
        if line not in lines:
            lines.append(line)
    target.write_text('\n'.join(lines) + '\n')
assert 'user=_app seinfo=platform name=com.sony.timekeep' in (product / 'etc/selinux/vendor_seapp_contexts').read_text()
assert b'vendor_timekeep' in (product / 'etc/selinux/vendor_sepolicy.cil').read_bytes()
run([str(root / 'out/host/linux-x86/bin/checkseapp'), '-p',
     str(product / 'etc/selinux/precompiled_sepolicy'), '-o', str(work / 'vendor_seapp_contexts.checked'),
     str(product / 'etc/selinux/vendor_seapp_contexts')])
report = {str(p.relative_to(product)): digest(p) for p in (
    product / 'bin/timekeep', product / 'app/TimeKeep/TimeKeep.apk',
    product / 'etc/selinux/precompiled_sepolicy', product / 'etc/selinux/vendor_sepolicy.cil')}
(work / 'built.json').write_text(json.dumps(report, indent=2) + '\n')
print(json.dumps(report, indent=2))
