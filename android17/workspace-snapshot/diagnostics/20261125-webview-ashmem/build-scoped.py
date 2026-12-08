"""Build Soong module outputs from the saved shards without regenerating the whole graph.

Usage (WSL): python3 build-scoped.py WORKDIR MODULE[,MODULE...] TARGET [TARGET...]
"""
from pathlib import Path
import re
import shutil
import subprocess
import sys

port = Path.home() / 'osprey-port'
root = port / 'lineage'
work = port / sys.argv[1]
work.mkdir(exist_ok=True)
modules = set(sys.argv[2].split(','))
targets = [arg for arg in sys.argv[3:] if arg != '--dry']
saved = (port / 'timekeep-scoped/recipes.ninja').read_text()
header = saved[:saved.index('\nsubninja')]

blocks = []
for shard in sorted((root / 'out/soong').glob('build.lineage_osprey.[0-9]*.ninja')):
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
aliases = []
for alias in sorted(set(re.findall(r'(?<![\w-])[A-Z][A-Za-z_]*-deps', text))):
    tool = shutil.which(alias[:-5].lower())
    if tool:
        aliases.append('build ' + alias + ': phony ' + tool)
for alias in sorted(set(re.findall(r'hostTool-[A-Za-z0-9_.+-]+-deps', text))):
    tool = 'out/host/linux-x86/bin/' + alias[9:-5]
    if (root / tool).is_file():
        aliases.append('build ' + alias + ': phony ' + tool)
for alias in sorted(set(re.findall(r'dedup-[0-9a-f]+', text))):
    aliases.append('build ' + alias + ': phony')
graph = work / 'recipes.ninja'
graph.write_text(text + '\n' + '\n'.join(aliases) + '\n')

ninja = root / 'prebuilts/build-tools/linux-x86/bin/ninja'
plan = subprocess.run([str(ninja), '-f', str(graph), '-n', *targets], cwd=root, text=True,
                      stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(work / 'plan.log').write_text(plan.stdout)
print(plan.stdout[-2500:], flush=True)
assert plan.returncode == 0, 'Review missing scoped dependencies'
if '--dry' not in sys.argv:
    subprocess.run([str(ninja), '-f', str(graph), '-j4', *targets], cwd=root, check=True)
