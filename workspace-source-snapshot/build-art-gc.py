from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
system = root / 'out/target/product/osprey/system'
files = list((system / 'framework/arm').glob('boot*'))
files += list((system / 'framework').glob('boot*.vdex'))
files += [system / 'build.prop', system / 'product/etc/build.prop']
targets = sorted({str(p.relative_to(root)) for p in files if not p.is_dir()})
assert targets and any(p.endswith('/boot.art') for p in targets)
cmd = ['prebuilts/build-tools/linux-x86/bin/ninja', '-j8', '-f',
       'out/combined-lineage_osprey.ninja', *targets]
print(f'Building {len(targets)} installed ART/config targets', flush=True)
with (workspace / 'art-gc-focused-build-20261003.log').open('w') as log:
    process = subprocess.Popen(cmd, cwd=root, stdout=subprocess.PIPE,
                               stderr=subprocess.STDOUT, text=True)
    for line in process.stdout:
        log.write(line)
        log.flush()
        print(line, end='', flush=True)
    result = process.wait()
if result:
    raise SystemExit(result)
assert (root / 'out/soong/dexpreopt/uffd_gc_flag.txt').read_text() == ''
assert 'ro.dalvik.vm.enable_uffd_gc=true' not in (system / 'build.prop').read_text()
assert 'ro.dalvik.vm.enable_uffd_gc=false' in (system / 'product/etc/build.prop').read_text()
print('ART rebuilt with UFFD GC disabled', flush=True)
