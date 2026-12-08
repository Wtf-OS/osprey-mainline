from pathlib import Path
import re

root = Path.home() / 'osprey-port/lineage'
common = root / 'device/motorola/msm8916-common'
policy = common / 'mainline-boot/sepolicy'

def append(path, entry):
    text = path.read_text()
    if entry not in text:
        path.write_text(text.rstrip() + '\n\n' + entry + '\n')

# The running kernel implements this class; use the platform's existing rules.
append(root / 'system/sepolicy/private/policy_capabilities', 'policycap memfd_class;')
append(policy / 'osprey_hardware.te', '''vndbinder_use(hal_camera_default)
allow vendor_osprey_rmtfs block_device:dir search;''')
append(policy / 'file_contexts', '/dev/block/zram0 u:object_r:swap_block_device:s0')
mmc = '/devices/platform/soc@0/7824900.mmc/mmc_host/mmc0/mmc0:0001/block/mmcblk0'
for path, label in {
    '/devices/platform/usb-id/extcon': 'sysfs_extcon',
    mmc + '/stat': 'sysfs_block',
    mmc + '/queue/discard_max_bytes': 'sysfs_block',
}.items():
    append(policy / 'genfs_contexts', f'genfscon sysfs {path} u:object_r:{label}:s0')
append(root / 'system/sepolicy/private/storaged.te', 'allow storaged sysfs_block:file r_file_perms;')
append(root / 'system/sepolicy/private/init.te', 'allow init sysfs_block:file w_file_perms;')
# devtmpfs is hidden under Android's /dev tmpfs. Only its kernel worker manages it.
kernel_policy = root / 'system/sepolicy/private/kernel.te'
kernel_policy.write_text(kernel_policy.read_text().replace(
    'allow kernel device:{ blk_file chr_file } { create setattr unlink };',
    'type_transition kernel device:blk_file block_device;\n'
    'allow kernel block_device:blk_file { create setattr unlink };\n'
    'allow kernel device:chr_file { create setattr unlink };'))
append(kernel_policy, '''# Native devtmpfs worker creates/removes nodes; ueventd labels the visible /dev.
allow kernel device:dir { write add_name remove_name };
type_transition kernel device:blk_file block_device;
allow kernel block_device:blk_file { create setattr unlink };
allow kernel device:chr_file { create setattr unlink };''')

# Label discovery paths separately from camera controls and sensor attributes.
append(policy / 'osprey_hardware.te', '''type vendor_sysfs_osprey_camera, fs_type, sysfs_type;
allow hal_camera_default vendor_sysfs_osprey_camera:dir r_dir_perms;
allow hal_camera_default vendor_sysfs_osprey_camera:file r_file_perms;
allow hal_camera_default vendor_sysfs_osprey_camera:lnk_file r_file_perms;
allow hal_camera_default sysfs_leds:dir search;''')
for entry in ('/dev/media[0-9]+', '/dev/v4l-subdev[0-9]+'):
    append(policy / 'file_contexts', entry + ' u:object_r:video_device:s0')
for path, label in {
    '/bus/media/devices': 'vendor_sysfs_osprey_camera',
    '/devices/platform/soc@0/1b0ac00.camss/media0': 'vendor_sysfs_osprey_camera',
    '/bus/iio/devices': 'vendor_sysfs_osprey_sensors',
    '/firmware/devicetree/base/soc@0/i2c@78ba000/magnetometer@c/compatible': 'vendor_sysfs_osprey_sensors',
    '/devices/platform/soc@0/a204000.remoteproc/modalias': 'vendor_sysfs_osprey_remoteproc',
    '/devices/platform/soc@0/78d9000.usb/ci_hdrc.0/udc': 'sysfs_android_usb',
}.items():
    append(policy / 'genfs_contexts', f'genfscon sysfs {path} u:object_r:{label}:s0')
# The hardware script already mounts firmware read-only with noload.
fstab = common / 'mainline-boot/fstab.osprey'
fstab.write_text(''.join(line for line in fstab.read_text().splitlines(keepends=True)
                        if '/dev/block/mmcblk0p1 /firmware ' not in line))
# Preserve the verified hardware startup while native init is investigated.
print('Configured memfd class, sysfs labels and hardware domains')
import runpy
runpy.run_path(str(Path(__file__).with_name('finish-selinux-startup.py')))
