from pathlib import Path
import json
import subprocess

root = Path('/home/debian/osprey-port/lineage')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android16-port')
plan = json.loads((stage / 'replay-plan.json').read_text())
results = []

def git(path, *args):
    return subprocess.run(['git', '-c', 'core.fileMode=false', '-c', 'core.autocrlf=false', '-C', str(root / path), *args], check=True)

for path, commits in plan.items():
    git(path, 'switch', '-c', 'lineage-23.2-mainline')
    for commit in commits:
        item = dict(path=path, source_commit=commit)
        if path == 'frameworks/av':
            item['status'] = 'already-upstream: memfd_create/ftruncate64 permitted'
        elif path == 'system/core':
            item['status'] = 'adapted: Android Common ioctl detection replaced by guarded POSIX check'
        else:
            patch = stage / 'patches' / (path.replace('/', '_') + '-' + commit[:7] + '.patch')
            check = subprocess.run(['git', '-C', str(root / path), 'apply', '--check', str(patch)], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            if check.returncode:
                item['status'] = 'needs-adaptation'
                item['diagnostic'] = check.stdout.decode()
            else:
                git(path, 'am', str(patch))
                item['status'] = 'applied'
        results.append(item)
        print(path, item['status'], flush=True)

core = root / 'system/core/libcutils/ashmem-dev.cpp'
text = core.read_text()
before = '''    if (ashmem_size != static_cast<int>(buf_size)) {
        ALOGE("ioctl(ASHMEM_GET_SIZE): %d != buf_size: %zd , no ashmem-memfd compat support",
              ashmem_size, buf_size);
        return false;
    }'''
after = '''    if (ashmem_size != static_cast<int>(buf_size)) {
        // Upstream mainline has sealed memfd, without Android Common's ashmem ioctl.
        struct stat st;
        if (ashmem_size != -1 || errno != ENOTTY ||
            !android::base::GetBoolProperty("debug.mainline.allow_memfd", false) ||
            fstat(fd, &st) == -1 || st.st_size != static_cast<off_t>(buf_size)) {
            ALOGE("ioctl(ASHMEM_GET_SIZE): %d != buf_size: %zd , no ashmem-memfd compat support",
                  ashmem_size, buf_size);
            return false;
        }
    }'''
assert text.count(before) == 1
core.write_text(text.replace(before, after))
git('system/core', 'add', 'libcutils/ashmem-dev.cpp')
git('system/core', 'diff', '--cached', '--check')
git('system/core', 'commit', '-m', 'fix(mainline): detect sealed memfd without Android ioctl')

common = root / 'device/motorola/msm8916-common/mainline.mk'
text = common.read_text()
assert '    debug.mainline.allow_memfd=true' in text
common.write_text(text.replace('    debug.mainline.allow_memfd=true', '    sys.use_memfd=true \\\n+    debug.mainline.allow_memfd=true'))
for path in ('device/motorola/osprey', 'device/motorola/msm8916-common'):
    git(path, 'add', 'BoardConfig.mk' if path.endswith('/osprey') else 'mainline.mk', 'lineage.dependencies', *(['device.mk'] if path.endswith('/osprey') else []))
    git(path, 'diff', '--cached', '--check')
    git(path, 'commit', '-m', 'feat(mainline): configure Android 16 userspace')
(stage / 'replay-results.json').write_text(json.dumps(results, indent=2) + '\n')
