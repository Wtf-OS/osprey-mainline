"""Install only the reviewed backlight/time artifacts; verify all writes."""
from pathlib import Path
import hashlib
import json
import subprocess
import sys
import time

stage_name = sys.argv[2] if len(sys.argv) == 3 else 'backlight-timekeep'
assert stage_name in ('backlight-timekeep', 'backlight-sequenced')
stage = Path(__file__).resolve().parent / stage_name
assert not (stage / 'REJECTED.txt').exists(), 'Rejected backlight build: see BACKLIGHT-TIMEKEEP.md'
manifest_name = sys.argv[1] if len(sys.argv) >= 2 else 'manifest.json'
assert manifest_name in ('manifest.json', 'backlight-only.json')
fix = json.loads((stage / manifest_name).read_text())
adb = [r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe', '-s', 'ZY2223C9DZ']

def shell(command):
    return subprocess.check_output(adb + ['shell', command], text=True, timeout=45).strip()

def remote_sha(path):
    return shell('sha256sum ' + path).split()[0]

assert shell('getprop ro.product.device') == 'osprey'
assert shell('getprop ro.build.version.sdk') == '37'
assert shell('id -u') == '0'
assert shell('getenforce') == 'Enforcing'
assert shell('uname -r') == fix['kernel_release']
old_boot = remote_sha('/dev/block/mmcblk0p31')
assert old_boot in (fix['previous_installed_boot_sha256'], fix['boot_sha256'])
assert 'PARTNAME=boot' in shell('cat /sys/class/block/mmcblk0p31/uevent')
hardware = (stage / 'vendor/bin/osprey-hardware.sh').read_text().strip()
live_hardware = shell('cat /vendor/bin/osprey-hardware.sh')
assert live_hardware in (hardware, hardware.replace('load bd65b60\n', '')), 'Review changed hardware startup before overwriting it'
if '/init.osprey.rc' in fix['files']:
    init = (stage / 'init.osprey.rc').read_text().strip()
    live_init = shell('cat /init.osprey.rc')
    load = '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod /vendor/lib/modules/bd65b60.ko\n'
    assert live_init in (init, init.replace(load, '')), 'Review changed init before overwriting it'

for remote, digest in fix['files'].items():
    assert (remote.startswith('/vendor/') or remote == '/init.osprey.rc') and '..' not in remote
    local = stage / remote.lstrip('/')
    assert hashlib.sha256(local.read_bytes()).hexdigest() == digest, remote
boot = stage / 'boot.img'
assert hashlib.sha256(boot.read_bytes()).hexdigest() == fix['boot_sha256']
shell('mkdir -p /data/local/tmp/backlight-timekeep')
subprocess.run(adb + ['push', str(stage / 'vendor'), '/data/local/tmp/backlight-timekeep/'], check=True, timeout=120)
subprocess.run(adb + ['push', str(boot), '/data/local/tmp/backlight-timekeep/boot.img'], check=True, timeout=90)
if '/init.osprey.rc' in fix['files']:
    subprocess.run(adb + ['push', str(stage / 'init.osprey.rc'), '/data/local/tmp/backlight-timekeep/init.osprey.rc'], check=True, timeout=30)
assert remote_sha('/data/local/tmp/backlight-timekeep/boot.img') == fix['boot_sha256']
for remote, digest in fix['files'].items():
    assert remote_sha('/data/local/tmp/backlight-timekeep' + remote) == digest, remote

try:
    shell('blockdev --setrw /dev/block/mmcblk0p41 && mount -o remount,rw /')
    for remote in fix['files']:
        parent = remote.rsplit('/', 1)[0] or '/'
        mode = '0755' if remote.startswith('/vendor/bin/') else '0644'
        shell('mkdir -p ' + parent + ' && cp /data/local/tmp/backlight-timekeep' + remote +
              ' ' + remote + '.new && chmod ' + mode + ' ' + remote + '.new && mv ' +
              remote + '.new ' + remote)
    if '/vendor/etc/selinux/precompiled_sepolicy' in fix['files']:
        # New exec types must exist in the active policy before assigning xattrs.
        shell('load_policy /vendor/etc/selinux/precompiled_sepolicy')
        assert shell('getenforce') == 'Enforcing'
    for remote in fix['files']:
        shell('restorecon ' + remote)
    if '/vendor/app/TimeKeep/TimeKeep.apk' in fix['files']:
        shell('restorecon /vendor/app && restorecon -R /vendor/app/TimeKeep')
    shell('sync')
    for remote, digest in fix['files'].items():
        assert remote_sha(remote) == digest, remote
finally:
    shell('mount -o remount,ro / && blockdev --setro /dev/block/mmcblk0p41')

shell('dd if=/data/local/tmp/backlight-timekeep/boot.img of=/dev/block/mmcblk0p31 bs=4096 && sync')
assert remote_sha('/dev/block/mmcblk0p31') == fix['boot_sha256']
assert shell('blockdev --getro /dev/block/mmcblk0p41') == '1'
# Anchor the first offset to the PC: a fresh phone boot can have build time.
shell('cmd alarm set-time ' + str(int(time.time() * 1000)))
assert abs(int(shell('date +%s')) - time.time()) < 5, 'Wall clock was not corrected'
raw_rtc = int(shell('cat /sys/class/rtc/rtc0/since_epoch'))
offset = int(time.time()) - raw_rtc
assert 1_700_000_000 < offset < 2_000_000_000
shell('setprop persist.vendor.timeadjust ' + str(offset))
assert shell('getprop persist.vendor.timeadjust') == str(offset)
receipt = dict(boot_sha256=fix['boot_sha256'], files=fix['files'],
               time_offset=offset, readback_verified=True, reboot_needed=True)
(stage / ('installed-' + manifest_name)).write_text(json.dumps(receipt, indent=2) + '\n')
print('Verified reviewed artifacts installed:', manifest_name, '; normal reboot required.')
