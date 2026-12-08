"""Use saved complete module recipes without regenerating the full Soong graph."""
from pathlib import Path
import json
import re
import shutil
import subprocess

port = Path.home()/'osprey-port'
root = port/'lineage'
work = port/'bluetooth-scoped'
work.mkdir(exist_ok=True)
saved = (port/'timekeep-scoped/recipes.ninja').read_text()
header = saved[:saved.index('\nsubninja')]
modules = {'Bluetooth', 'BluetoothLib', 'com.android.bt'}
blocks = []
for shard in sorted((root/'out/soong').glob('build.lineage_osprey.[0-9].ninja')):
    current = []
    keep = False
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
assert blocks and any('# Module:  BluetoothLib\n' in b for b in blocks)
graph = work/'recipes.ninja'
text = header+'\n'+''.join(blocks)
aliases = []
for alias in sorted(set(re.findall(r'(?<![\w-])[A-Z][A-Za-z_]*-deps', text))):
    tool = shutil.which(alias[:-5].lower())
    assert tool, alias
    aliases.append('build '+alias+': phony '+tool)
for alias in sorted(set(re.findall(r'hostTool-[A-Za-z0-9_.+-]+-deps', text))):
    tool = 'out/host/linux-x86/bin/'+alias[9:-5]
    if (root/tool).is_file():
        aliases.append('build '+alias+': phony '+tool)
graph.write_text(text+'\n'+'\n'.join(aliases)+'\n')
ninja = root/'prebuilts/build-tools/linux-x86/bin/ninja'
target = 'out/soong/.intermediates/packages/modules/Bluetooth/apex/com.android.bt/android_common_com.android.bt/com.android.bt.capex'
plan = subprocess.run([str(ninja), '-f', str(graph), '-n', target], cwd=root,
                      text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
(work/'plan.log').write_text(plan.stdout)
print(plan.stdout[-12000:], flush=True)
assert plan.returncode == 0, 'Review missing scoped dependencies'
subprocess.run([str(ninja), '-f', str(graph), '-j4', '-d', 'keeprsp', target], cwd=root, check=True)
