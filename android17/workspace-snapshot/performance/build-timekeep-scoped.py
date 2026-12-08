"""One-shot recovery of TimeKeep recipes from this interrupted build graph."""
from pathlib import Path
import json
import re
import subprocess

root = Path.home() / 'osprey-port/lineage'
work = Path.home() / 'osprey-port/timekeep-scoped'
work.mkdir(exist_ok=True)
ninja = root / 'prebuilts/build-tools/linux-x86/bin/ninja'
toolbox = 'out/soong/.intermediates/system/core/toolbox/toolbox_vendor/android_vendor_arm_armv8-a_cortex-a53'
sepolicy = 'out/soong/.intermediates/system/sepolicy/'
targets = {
    'compile': toolbox + '/obj/system/core/toolbox/getevent.o',
    'link': toolbox + '/unstripped/toolbox',
    'vendor_conf': sepolicy + 'vendor_sepolicy.conf/android_common/osprey/vendor_sepolicy.conf',
    'unversioned': sepolicy + 'vendor_sepolicy.unversioned.cil/android_common/osprey/vendor_sepolicy.unversioned.cil',
    'vendor_cil': sepolicy + 'vendor_sepolicy.cil/android_common/osprey/vendor_sepolicy.cil',
    'precompiled': sepolicy + 'precompiled_sepolicy/android_common/osprey/precompiled_sepolicy',
}
commands = {}
# Read only the complete saved shard containing these targets. The cancelled
# full analysis left the primary graph incomplete; do not build from that graph.
main = (root / 'out/soong/build.lineage_osprey.ninja').read_text()
header_end = main.index('\nbuild ')
recipes = work / 'recipes.ninja'
shard = (root / 'out/soong/build.lineage_osprey.9.ninja').read_text()
shard_snapshot = work / 'saved-shard.ninja'
corrupt = shard.index('/andre/radix_sort -I')
cut = shard.rfind('\n# Module:', 0, corrupt)
assert cut > 0 and all(target in shard[:cut] for target in targets.values())
shard_snapshot.write_text(shard[:cut] + '\n')
extra = (root / 'out/soong/build.lineage_osprey.8.ninja').read_text()
start = extra.index('# Module:  precompiled_sepolicy\n')
end = extra.index('# Module:', start + 10)
recipes.write_text('pool highmem_pool\n  depth = 2\n' + main[:header_end] + '\nsubninja ' + str(shard_snapshot) + '\n' + extra[start:end])
link_pos = shard.index(targets['link'] + ':')
link_start = shard.rfind('\nbuild ', 0, link_pos)
link_end = shard.index('\nbuild ', link_pos)
rsp = re.search(r'^    libFlags = (.*)$', shard[link_start:link_end], re.M)
assert rsp, 'Link library list is required'
commands['link_libflags'] = rsp.group(1)
for name, target in targets.items():
    command = subprocess.check_output([str(ninja), '-f', str(recipes),
                                       '-t', 'commands', '-s', target], cwd=root, text=True)
    if not command.strip():
        print(subprocess.check_output([str(ninja), '-f', str(recipes), '-t', 'query', target], cwd=root, text=True))
        continue
    assert command.strip() and len(command.splitlines()) == 1, name
    commands[name] = command.strip()
    (work / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
    print(name, len(command), command[-1800:], flush=True)
(work / 'commands.json').write_text(json.dumps(commands, indent=2) + '\n')
Path(__file__).with_name('timekeep-recipes.json').write_text(json.dumps(commands, indent=2) + '\n')
