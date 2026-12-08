from pathlib import Path
import difflib
import hashlib
import json
import os
import shutil
import subprocess

port = Path('/home/debian/osprey-port')
kernel = port / 'linux-mainline-osprey'
out = port / 'mainline-a16-out'
perf = Path(__file__).resolve().parent
source = kernel / 'drivers/gpu/drm/msm/msm_drv.c'
backup = perf / 'msm_drv-before-split-prime-import.c'
if not backup.exists():
    backup.write_text(source.read_text())
before = backup.read_text()
after = before
for name in ('msm_kms_driver', 'msm_gpu_driver'):
    start = after.index('static const struct drm_driver ' + name + ' = {')
    end = after.index('\n};', start)
    block = after[start:end]
    assert '.gem_prime_import ' not in block
    needle = '\t.gem_prime_import_sg_table = msm_gem_prime_import_sg_table,'
    assert block.count(needle) == 1
    block = block.replace(needle, '\t.gem_prime_import   = msm_gem_prime_import,\n' + needle)
    after = after[:start] + block + after[end:]
assert after.count('.gem_prime_import   = msm_gem_prime_import,') == 3
assert source.read_text() in (before, after), 'Unexpected concurrent source changes'
source.write_text(after)
(perf / 'msm-split-prime-import.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True),
    fromfile='a/drivers/gpu/drm/msm/msm_drv.c', tofile='b/drivers/gpu/drm/msm/msm_drv.c')))
config = (out / '.config').read_bytes()
env = os.environ.copy()
env['PATH'] = str(port / 'lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin') + ':' + env['PATH']
subprocess.run(['make', '-C', str(kernel), 'O=' + str(out), 'ARCH=arm64', 'LLVM=1', '-j4',
                'modules'], env=env, check=True)
assert (out / '.config').read_bytes() == config, 'Kernel configuration changed'
module = out / 'drivers/gpu/drm/msm/msm.ko'
output = perf / 'msm-split-prime-import.ko'
shutil.copy2(module, output)
result = {'sha256': hashlib.sha256(output.read_bytes()).hexdigest(),
          'size': output.stat().st_size, 'source_sha256': hashlib.sha256(source.read_bytes()).hexdigest(),
          'kernel_config_sha256': hashlib.sha256(config).hexdigest(),
          'kernel_release': (out / 'include/config/kernel.release').read_text().strip()}
(perf / 'msm-split-prime-import-build.json').write_text(json.dumps(result, indent=2) + '\n')
print(result)
