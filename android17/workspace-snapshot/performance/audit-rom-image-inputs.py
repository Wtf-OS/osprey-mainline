from pathlib import Path
import json
import re
import subprocess

root = Path.home() / 'osprey-port/lineage'
product = root / 'out/target/product/osprey'
graph = root / 'out/build-lineage_osprey.ninja'
prefix = 'out/target/product/osprey/obj/PACKAGING/system_intermediates/file_list.txt'
lines = [line for line in graph.read_text().splitlines()
         if line.startswith(' rspfile_content = ') and prefix in line]
assert len(lines) == 1
paths = set(re.findall(r'echo "([^"]+)" >> '+re.escape(prefix), lines[0]))
paths.update('vendor/lib/'+name+'.so' for name in ('pixel-power-ext-V1-ndk', 'pixelatoms-cpp'))
assert len(paths) > 4000 and 'build.prop' in paths
original = set((product/'obj/PACKAGING/system_intermediates/file_list.txt').read_text().splitlines())
actual = {str(p.relative_to(product/'system')) for p in (product/'system').rglob('*')
          if p.is_file() or p.is_symlink()}
report = {'graph_files': len(paths), 'original_files': len(original),
          'graph_added': sorted(paths-original), 'graph_removed': sorted(original-paths),
          'missing_product': sorted(paths-actual), 'outside_graph': sorted(actual-paths)}
out = Path(__file__).with_name('rom-image-input-audit.json')
out.write_text(json.dumps(report, indent=2)+'\n')
print(json.dumps(report, indent=2))
targets = ['out/target/product/osprey/system/'+p for p in report['missing_product']]
commands = subprocess.check_output([
    'prebuilts/build-tools/linux-x86/bin/ninja', '-f', 'out/combined-lineage_osprey.ninja',
    '-t', 'commands', '-s', *targets], cwd=root, text=True) if targets else ''
Path(__file__).with_name('rom-missing-copy-commands.txt').write_text(commands)
