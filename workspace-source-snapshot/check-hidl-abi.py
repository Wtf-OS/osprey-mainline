from pathlib import Path
import subprocess, shutil, json, hashlib
root = Path('/home/debian/osprey-port/lineage')
workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/hidl-fix-20261003')
readelf = root / 'prebuilts/clang/host/linux-x86/clang-r530567/bin/llvm-readelf'
results = []
for variant, relative in [('system', 'lib/libhidlbase.so'), ('vendor', 'vendor/lib/libhidlbase.so')]:
    before = workspace / f'libhidlbase-{variant}-before.so'
    after = root / 'out/target/product/osprey/system' / relative
    def symbols(path):
        output = subprocess.check_output([str(readelf), '--dyn-syms', '--wide', str(path)], text=True)
        exported, required = set(), set()
        for line in output.splitlines():
            fields = line.split()
            if len(fields) < 8 or not fields[0].rstrip(':').isdigit():
                continue
            if fields[4] == 'GLOBAL' and fields[6] == 'UND':
                required.add(fields[7])
            elif fields[4] in ('GLOBAL', 'WEAK') and fields[6] != 'UND':
                exported.add(fields[7])
        return exported, required
    old_exports, old_required = symbols(before)
    new_exports, new_required = symbols(after)
    missing = sorted(old_exports - new_exports)
    added_required = sorted(new_required - old_required)
    assert not missing, missing
    assert not added_required, added_required
    def needed(path):
        output = subprocess.check_output([str(readelf), '-d', str(path)], text=True)
        return sorted(line.split('[')[1].split(']')[0] for line in output.splitlines() if '(NEEDED)' in line)
    assert needed(before) == needed(after)
    target = workspace / f'libhidlbase-{variant}-fixed.so'
    shutil.copy2(after, target)
    results.append(dict(variant=variant, missing_exports=missing, added_required=added_required,
                        needed=needed(after), sha256=hashlib.sha256(target.read_bytes()).hexdigest()))
(workspace / 'abi-check.json').write_text(json.dumps(results, indent=2) + '\n')
print(json.dumps(results, indent=2))
