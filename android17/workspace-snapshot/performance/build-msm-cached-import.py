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
driver = kernel / 'drivers/gpu/drm/msm/msm_drv.c'
header = kernel / 'drivers/gpu/drm/msm/msm_drv.h'
prime = kernel / 'drivers/gpu/drm/msm/msm_gem_prime.c'
before = {path: path.read_text() for path in (driver, header, prime)}
after = dict(before)
for name in ('msm_kms_driver', 'msm_gpu_driver'):
    start = after[driver].index('static const struct drm_driver ' + name + ' = {')
    end = after[driver].index('\n};', start)
    block = after[driver][start:end]
    needle = '\t.gem_prime_import   = msm_gem_prime_import,'
    assert block.count(needle) == 1
    block = block.replace(needle, '\t.gem_prime_import   = msm_gem_prime_import_cached,')
    after[driver] = after[driver][:start] + block + after[driver][end:]
needle = 'struct drm_gem_object *msm_gem_prime_import(struct drm_device *dev, struct dma_buf *buf);'
assert after[header].count(needle) == 1
after[header] = after[header].replace(needle, needle + '\nstruct drm_gem_object *msm_gem_prime_import_cached(struct drm_device *dev, struct dma_buf *buf);')
needle = 'struct drm_gem_object *msm_gem_prime_import_sg_table('
assert after[prime].count(needle) == 1
after[prime] = after[prime].replace(needle, '''struct drm_gem_object *msm_gem_prime_import_cached(struct drm_device *dev,
\t\t\t\t\t       struct dma_buf *buf)
{
\tif (buf->ops == &msm_gem_prime_dmabuf_ops) {
\t\tstruct drm_gem_object *obj = buf->priv;

\t\tif (obj->dev == dev &&
\t\t    (to_msm_bo(obj)->flags & MSM_BO_CACHE_MASK) == MSM_BO_CACHED) {
\t\t\tdrm_gem_object_get(obj);
\t\t\treturn obj;
\t\t}
\t}

\t/* shortcut: Keep legacy WC imports until shared GPU mapping lifetimes are fixed. */
\treturn drm_gem_prime_import(dev, buf);
}

''' + needle)
patch = []
for path in before:
    backup = perf / ('cached-import-before-' + path.name)
    assert not backup.exists(), 'Preserve the first trial checkpoint'
    backup.write_text(before[path])
    path.write_text(after[path])
    relative = path.relative_to(kernel).as_posix()
    patch += difflib.unified_diff(before[path].splitlines(True), after[path].splitlines(True),
                                 fromfile='a/' + relative, tofile='b/' + relative)
(perf / 'msm-cached-prime-import.patch').write_text(''.join(patch))
config = (out / '.config').read_bytes()
env = os.environ.copy()
env['PATH'] = str(port / 'lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin') + ':' + env['PATH']
subprocess.run(['make', '-C', str(kernel), 'O=' + str(out), 'ARCH=arm64', 'LLVM=1', '-j4', 'modules'], env=env, check=True)
assert (out / '.config').read_bytes() == config
target = perf / 'msm-cached-prime-import.ko'
shutil.copy2(out / 'drivers/gpu/drm/msm/msm.ko', target)
result = {'sha256': hashlib.sha256(target.read_bytes()).hexdigest(), 'size': target.stat().st_size}
(perf / 'msm-cached-prime-import-build.json').write_text(json.dumps(result, indent=2) + '\n')
print(result)
