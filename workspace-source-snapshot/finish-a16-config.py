from pathlib import Path
import json
import subprocess

root = Path('/home/debian/osprey-port/lineage')
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android16-port')
results = json.loads((stage / 'replay-results.json').read_text())
for result in results:
    if result['path'] == 'hardware/interfaces':
        text = (root / result['path'] / 'bluetooth/aidl/default/net_bluetooth_mgmt.cpp').read_text()
        assert '// Unblock Bluetooth.\n  rfkill(0);' in text
        result['status'] = 'already-upstream: rfkill unblocked before HCI_USER'
        result.pop('diagnostic', None)
    elif result['path'] == 'frameworks/base':
        result['status'] = 'not-carried: workaround for mixed Android 15 boot-framework/services flags'
        result.pop('diagnostic', None)

path = 'external/swiftshader'
subprocess.run(['git', '-C', str(root / path), 'switch', '-c', 'lineage-23.2-mainline'], check=True)
patch = stage / 'patches/external_swiftshader-bgra.patch'
check = subprocess.run(['git', '-C', str(root / path), 'apply', '--check', str(patch)])
if check.returncode == 0:
    subprocess.run(['git', '-C', str(root / path), 'apply', '--index', str(patch)], check=True)
    subprocess.run(['git', '-C', str(root / path), 'commit', '-m', 'fix(mainline): support BGRA buffers in software Vulkan fallback'], check=True)
    results.append(dict(path=path, status='applied'))
else:
    results.append(dict(path=path, status='needs-adaptation'))
(stage / 'replay-results.json').write_text(json.dumps(results, indent=2) + '\n')

common = root / 'device/motorola/msm8916-common/mainline.mk'
text = common.read_text()
text = text.replace('    android.hardware.light@2.0-service.msm8916\n', '    android.hardware.light@2.0-service.msm8916 \\\n+    android.hardware.health-service.example \\\n+    android.hardware.power-service.example\n')
common.write_text(text)
component = 'device/motorola/msm8916-common'
subprocess.run(['git', '-C', str(root / component), 'add', 'mainline.mk'], check=True)
subprocess.run(['git', '-C', str(root / component), 'commit', '-m', 'feat(mainline): add generic health and power services'], check=True)
(stage / 'README.md').write_text('''# Android 16 osprey mainline migration

Base: LineageOS lineage-23.2, Android 16. Target: lineage_osprey,
trunk_staging, userdebug, ARM 32-bit userspace. Source components with changes
use the separate local lineage-23.2-mainline branch.

The userspace product does not build kernel 3.10 or its CAF HALs. Linux 7 and
lk2nd remain separate boot-package inputs. This is not yet a validated bootable
Android 16 package; existing Android 15 runtime overlays must not be assumed
ABI-compatible or blindly carried into the final package.

replay-results.json records carried patches and upstream replacements.
Android Common ashmem/memfd ioctl detection has a guarded POSIX fallback for
mainline, keeping the existing region size seals and protections.
The old processgroup/RefBase/netd/DNS failure bypasses are not used.
The IME patch for mismatched Android 15 framework flags is not carried.

Local Meson subprojects and the unused legacy system/qcom tree have .find-ignore
markers so the Android module finder does not scan their obsolete Android.mk.
''')
