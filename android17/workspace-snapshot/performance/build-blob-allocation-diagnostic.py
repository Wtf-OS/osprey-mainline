from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path('/home/debian/osprey-port/lineage')
perf = Path(__file__).resolve().parent
source = root / 'external/minigbm/msm.c'
original = source.read_text()
needle = '\treq.size = bo->meta.total_size;'
assert original.count(needle) == 1 and 'msm_cpu_only_blob' in original
diagnostic = original.replace(needle, '''\tif (bo->meta.format == DRM_FORMAT_R8 && bo->meta.height == 1)
\t\tdrv_loge("JPEG allocation width=%u height=%u usage=%" PRIx64 " modifier=%" PRIx64 " flags=%x cached=%d\\n",
\t\t\t bo->meta.width, bo->meta.height, bo->meta.use_flags, modifier,
\t\t\t req.flags, bo->meta.cached);
''' + needle)
targets = [f'out/soong/.intermediates/external/minigbm/{name}/android_vendor_arm_armv8-a_cortex-a53_shared/{name}.so'
           for name in ('libminigbm_gralloc', 'libminigbm_gralloc_msm')]
try:
    source.write_text(diagnostic)
    subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja', '-j4', '-f',
                    'out/combined-lineage_osprey.ninja', *targets], cwd=root, check=True)
    hashes = {}
    for target in targets:
        name = Path(target).stem
        output = perf / (name + '-blob-allocation-diagnostic.so')
        shutil.copy2(root / target, output)
        hashes[name] = hashlib.sha256(output.read_bytes()).hexdigest()
    (perf / 'blob-allocation-diagnostic-hashes.json').write_text(json.dumps(hashes, indent=2) + '\n')
    print(hashes)
finally:
    source.write_text(original)
    assert source.read_text() == original
