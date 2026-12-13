from pathlib import Path
import subprocess
root = Path('/home/debian/osprey-port/lineage')
commits = [
    ('system/libhidl', ['transport/ServiceManagement.cpp'],
     'perf(hidl): remove fixed HAL lookup delay',
     'Keep transport selection, interface checks and declared-service\nnotification retries. Avoid sleeping on every legacy lookup.'),
    ('device/motorola/osprey', ['lineage_osprey.mk'],
     'fix(osprey): disable unsupported UFFD GC',
     'Kernel 3.10 lacks userfaultfd. Use compatible read-barrier\nsettings for dexpreopt and runtime.'),
    ('packages/apps/Trebuchet', ['quickstep/src/com/android/launcher3/statehandlers/DesktopVisibilityController.java'],
     'fix(launcher): keep phone resumed after cancel', None),
    ('packages/apps/Trebuchet', ['src/com/android/launcher3/config/FeatureFlags.java'],
     'fix(launcher): retain legacy phone navigation', None),
    ('kernel/motorola/msm8916', ['block/blk-cgroup.c', 'kernel/cpuset.c'],
     'fix(cgroups): allow CAP_SYS_NICE task placement',
     'Android task-profile placement needs scheduling authority across\nUIDs. Preserve generic root and task-owner checks.'),
    ('kernel/motorola/msm8916', ['mm/vmscan.c'],
     'fix(reclaim): scan small LRUs under pressure',
     'Use zone-wide file counts during global reclaim and round forced\nscans up so kswapd can progress with small per-cgroup LRUs.'),
]
results = []
for repository, paths, subject, body in commits:
    cwd = root / repository
    subprocess.run(['git', 'diff', '--check', '--', *paths], cwd=cwd, check=True)
    changed = subprocess.run(['git', 'diff', '--quiet', 'HEAD', '--', *paths], cwd=cwd)
    if changed.returncode == 0:
        continue
    assert changed.returncode == 1
    command = ['git', 'commit', '--only', '-m', subject]
    if body:
        command += ['-m', body]
    subprocess.run([*command, '--', *paths], cwd=cwd, check=True)
    commit = subprocess.check_output(['git', 'rev-parse', '--short', 'HEAD'], cwd=cwd, text=True).strip()
    results.append(f'{repository}\t{commit}\t{subject}')
output = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/reviewed-fix-commits-20261003.txt')
output.write_text('\n'.join(results) + '\n')
print('\n'.join(results))
