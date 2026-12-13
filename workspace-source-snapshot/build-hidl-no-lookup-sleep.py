from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
workspace = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey')
source = root / 'system/libhidl/transport/ServiceManagement.cpp'
text = source.read_text()
replacement = '''    // Query immediately: a delay here stalls every legacy HAL lookup, including
    // available services and optional graphics versions. Declared hwbinder
    // services retain notification-based retries below when requested.

'''
if replacement not in text:
    start = text.index('    if (!kEnforceVintfManifest) {', text.index('sp<::android::hidl::base::V1_0::IBase> getRawServiceInternal'))
    end = text.index('    for (int tries = 0;', start)
    old = text[start:end]
    assert 'sleep(1);' in old and old.count('sleep(') == 1
    source.write_text(text[:start] + replacement + text[end:])
subprocess.run(['git', 'diff', '--check'], cwd=root / 'system/libhidl', check=True)
subprocess.run(['git', 'diff', '--', 'transport/ServiceManagement.cpp'], cwd=root / 'system/libhidl', check=True)
targets = ['out/target/product/osprey/system/lib/libhidlbase.so',
           'out/target/product/osprey/system/vendor/lib/libhidlbase.so']
with (workspace / 'hidl-no-lookup-sleep-build.log').open('w') as log:
    result = subprocess.run(['prebuilts/build-tools/linux-x86/bin/ninja', '-j8', '-f',
                             'out/combined-lineage_osprey.ninja', *targets],
                            cwd=root, stdout=log, stderr=subprocess.STDOUT)
raise SystemExit(result.returncode)

