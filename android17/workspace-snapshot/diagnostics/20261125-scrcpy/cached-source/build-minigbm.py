"""Rebuild the vendor minigbm libraries from the saved Soong recipes (no full graph regen)."""
from pathlib import Path
import hashlib
import re
import shutil
import subprocess

port = Path.home() / 'osprey-port'
root = port / 'lineage'
work = port / 'minigbm-cached-scoped'
work.mkdir(exist_ok=True)
here = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/'
            '20261125-scrcpy/cached-source/out')
here.mkdir(parents=True, exist_ok=True)
saved = (port / 'timekeep-scoped/recipes.ninja').read_text()
header = saved[:saved.index('\nsubninja')]
modules = {'libminigbm_gralloc', 'libminigbm_gralloc_msm'}
variant = 'android_vendor_arm_armv8-a_cortex-a53_shared'
targets = [f'out/soong/.intermediates/external/minigbm/{m}/{variant}/{m}.so' for m in sorted(modules)]

blocks = []
for shard in sorted((root / 'out/soong').glob('build.lineage_osprey.[0-9].ninja')):
    current, keep = [], False
    with shard.open() as stream:
        for line in stream:
            if line.startswith('# Module:'):
                if keep:
                    blocks.append(''.join(current))
                keep = line.split(':', 1)[1].strip() in modules
                current = []
            if keep:
                current.append(line)
    if keep:
        blocks.append(''.join(current))
text = header + '\n' + ''.join(blocks)
for target in targets:
    assert f'build {target}' in text or f' {target}:' in text or target in text, target
aliases = []
for alias in sorted(set(re.findall(r'(?<![\w-])[A-Z][A-Za-z_]*-deps', text))):
    tool = shutil.which(alias[:-5].lower())
    assert tool, alias
    aliases.append('build ' + alias + ': phony ' + tool)
for alias in sorted(set(re.findall(r'hostTool-[A-Za-z0-9_.+-]+-deps', text))):
    tool = 'out/host/linux-x86/bin/' + alias[9:-5]
    if (root / tool).is_file():
        aliases.append('build ' + alias + ': phony ' + tool)
# The scoped build uses generated headers from the full build.
for alias in sorted(set(re.findall(r'dedup-[0-9a-f]+', text))):
    aliases.append('build ' + alias + ': phony')
graph = work / 'recipes.ninja'
graph.write_text(text + '\n' + '\n'.join(aliases) + '\n')

ninja = root / 'prebuilts/build-tools/linux-x86/bin/ninja'
plan = subprocess.run([str(ninja), '-f', str(graph), '-n', *targets], cwd=root, text=True,
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(work / 'plan.log').write_text(plan.stdout)
print(plan.stdout[-3000:], flush=True)
assert plan.returncode == 0, 'Review missing scoped dependencies'
subprocess.run([str(ninja), '-f', str(graph), '-j4', *targets], cwd=root, check=True)

# Stage stripped copies like the product install step does.
for module, target in zip(sorted(modules), targets):
    stripped = root / target.replace(f'/{module}.so', f'/stripped/{module}.so')
    source = stripped if stripped.is_file() else root / target
    out = here / f'{module}.so'
    shutil.copy2(source, out)
    print(module, source.relative_to(root), hashlib.sha256(out.read_bytes()).hexdigest())
