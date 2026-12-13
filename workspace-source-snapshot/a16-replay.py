from pathlib import Path
import json
import subprocess

root = Path('/home/debian/osprey-port/lineage')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
saved = stage / 'android15-backup-before16/source-state'
patches = stage / 'android16-port/patches'
patches.mkdir(parents=True, exist_ok=True)

# Mainline fixes only. The legacy runtime/netd bypasses are intentionally absent.
plan = {
    'frameworks/native': ['7a0527c3e6e841f5c34cf48acb85b4a9587609f9'],
    'frameworks/av': ['ea2c16eb0d8037693028dfe486e2a20a21f24071'],
    'system/core': ['29f1ceb707758bd4d887b4eb7b5ff409ef6e9f99'],
    'system/libhidl': ['b6efd8403735aed845f9f6d10e3b1d3cd2addb76'],
    'system/memory/lmkd': ['ebd6064dee7a652f9537d95f0e7f002cbb3faa49'],
    'external/mesa3d': ['b06f7d4f5032fe4869a49f60c3672ad52565ee5b'],
    'external/minigbm': ['3c2309eba153f88c8c902bdbb81000004c97e48f'],
    'external/drm_hwcomposer': ['ca10cbbe74feb2d2f1854fb0ffbf7118730e18d2'],
    'frameworks/opt/net/wifi': ['03ef316229edac11b332ee5b40cea9c899fa0051'],
    'hardware/interfaces': ['121376f99d2f5a570c710d94a92c92d7363d8b19'],
    'frameworks/base': ['85e3b27e2e6a0a05aca866c07ad8785cbda4640d'],
}

for path, commits in plan.items():
    for commit in commits:
        dest = patches / (path.replace('/', '_') + '-' + commit[:7] + '.patch')
        if not dest.exists():
            data = subprocess.check_output(['git', '-C', str(root / path), 'format-patch', '-1', commit, '--stdout'])
            dest.write_bytes(data)
(patches / 'external_swiftshader-bgra.patch').write_bytes((saved / 'external/swiftshader/working.patch').read_bytes())
(patches.parent / 'replay-plan.json').write_text(json.dumps(plan, indent=2) + '\n')
print('Exported', sum(map(len, plan.values())), 'mainline commits and SwiftShader patch', flush=True)
