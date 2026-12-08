from pathlib import Path
import subprocess

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
stage = w / 'venus-codec2-stage'
binary = stage / 'bin/hw/android.hardware.media.c2-service-v4l2'
paths = [(binary, '$ORIGIN/../../lib/venus-codec2')]
paths += [(p, '$ORIGIN') for p in (stage / 'lib/venus-codec2').glob('*.so')]
assert len(paths) == 68
for p, runpath in paths:
    assert p.read_bytes()[:6] == b'\x7fELF\x01\x01', p
    subprocess.run(['patchelf', '--set-rpath', runpath, str(p)], check=True)
    assert subprocess.check_output(['patchelf', '--print-rpath', str(p)], text=True).strip() == runpath
rc = stage / 'etc/init/android.hardware.media.c2-service-v4l2.rc'
s = rc.read_text()
rc.write_text(s.replace('    setenv LD_LIBRARY_PATH /vendor/lib/venus-codec2\n', ''))
startup = ('on init\n'
           '    setprop media.c2.hal.selection aidl\n'
           '    setprop ro.vendor.v4l2_codec2.encoder.supported.h264 true\n'
           '    setprop ro.vendor.v4l2_codec2.encode_concurrent_instances 1\n\n')
if not rc.read_text().startswith(startup):
    rc.write_text(startup + rc.read_text())
assert rc.read_text().count('setprop media.c2.hal.selection aidl') == 1
tree = Path('/home/debian/osprey-port/lineage')
policy_rel = 'frameworks/av/media/codec2/hal/services/seccomp_policy/android.hardware.media.c2-default-arm.policy'
for policy in (tree / policy_rel, stage / 'etc/seccomp_policy/android.hardware.media.c2-default-seccomp_policy'):
    text = policy.read_text()
    if 'eventfd2:' not in text:
        policy.write_text(text + '\n# V4L2 poll interruption uses a nonblocking eventfd.\neventfd2: 1\n')
    assert policy.read_text().count('eventfd2:') == 1
product = tree / 'device/motorola/msm8916-common/mainline.mk'
text = product.read_text()
for setting in ('PRODUCT_SYSTEM_PROPERTIES += media.c2.hal.selection=aidl',
                'PRODUCT_VENDOR_PROPERTIES += ro.vendor.v4l2_codec2.encoder.supported.h264=true'):
    if setting not in text:
        text += '\n' + setting + '\n'
product.write_text(text)
print('RUNPATH verified for the service and its 67 private ELF libraries.')
