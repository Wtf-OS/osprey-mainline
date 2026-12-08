from pathlib import Path
import re

root = Path.home() / 'osprey-port/lineage'
common = root / 'device/motorola/msm8916-common'
policy = common / 'mainline-boot/sepolicy'

def append(path, entry):
    text = path.read_text()
    if entry not in text:
        path.write_text(text.rstrip() + '\n\n' + entry + '\n')

hardware = policy / 'osprey_hardware.te'
existing = hardware.read_text()
if '\ntype vendor_osprey_ipa_exec,' in existing:
    hardware.write_text(existing.split('\ntype vendor_osprey_ipa_exec,', 1)[0].rstrip() + '\n')
append(hardware, '''type vendor_osprey_ipa_exec, exec_type, vendor_file_type, file_type;
type vendor_sysfs_osprey_flash, fs_type, sysfs_type;
type vendor_sysfs_osprey_firmware_path, fs_type, sysfs_type;
type vendor_sysfs_osprey_framebuffer_unbind, fs_type, sysfs_type;
type vendor_sysfs_osprey_backlight_class, fs_type, sysfs_type;
# libcamera isolates the ISP worker with CLONE_NEWUSER and CLONE_NEWNET.
allow hal_camera_default self:user_namespace create;
allow hal_camera_default self:cap_userns sys_admin;
type vendor_osprey_ipa, domain;
type vendor_osprey_ipa_tmpfs, file_type;
domain_auto_trans(hal_camera_default, vendor_osprey_ipa_exec, vendor_osprey_ipa)
tmpfs_domain(vendor_osprey_ipa)
allow vendor_osprey_ipa hal_camera_default:fd use;
allow hal_camera_default vendor_osprey_ipa:fd use;
allow vendor_osprey_ipa hal_camera_default:unix_dgram_socket { read write getattr getopt setopt sendto };
allow vendor_osprey_ipa hal_camera_default:memfd_file { read write getattr map };
allow hal_camera_default vendor_osprey_ipa:memfd_file { read write getattr map };
allow vendor_osprey_ipa vendor_configs_file:file r_file_perms;
allow hal_camera_default vendor_sysfs_osprey_flash:dir search;
allow hal_camera_default vendor_sysfs_osprey_flash:file rw_file_perms;
# Init creates only the EFS directory and links; rmtfs keeps writes in RAM.
allow vendor_init vendor_osprey_rmtfs_data_file:dir create_dir_perms;
allow vendor_init vendor_osprey_rmtfs_data_file:lnk_file create_file_perms;''')
append(hardware, '''allow init vendor_sysfs_osprey_firmware_path:file w_file_perms;
# QRTR's reserved control port requires this capability in the kernel.
allow vendor_osprey_rmtfs self:capability net_admin;
allow block_device device:filesystem associate;
allow init vendor_sysfs_osprey_framebuffer_unbind:file w_file_perms;
allow hal_graphics_composer_default vendor_sysfs_osprey_backlight_class:dir r_dir_perms;
allow hal_light_default vendor_sysfs_osprey_backlight_class:dir search;
type vendor_osprey_firmware_fs, fs_type, contextmount_type;
allow vendor_osprey_firmware_file vendor_osprey_firmware_fs:filesystem associate;
allow installd vendor_osprey_firmware_fs:filesystem quotaget;
# Native devtmpfs also creates and removes the parent directory for DRM nodes.
allow kernel device:dir { create rmdir };
vendor_restricted_prop(vendor_osprey_display_prop)
get_prop(surfaceflinger, vendor_osprey_display_prop)
set_prop(vendor_init, vendor_osprey_display_prop)
hal_client_domain(hal_thermal_default, hal_power)
hal_client_domain(hal_camera_default, hal_graphics_allocator)
vendor_restricted_prop(vendor_osprey_camera_queue_prop)
get_prop(hal_camera_default, vendor_osprey_camera_queue_prop)
set_prop(vendor_init, vendor_osprey_camera_queue_prop)
hal_client_domain(hal_graphics_composer_default, hal_graphics_allocator)''')
for direction in ('req', 'res'):
    name = f'ro.vendor.camera.{direction}.fmq.size'
    append(policy / 'property_contexts', f'{name} u:object_r:vendor_osprey_camera_queue_prop:s0 exact int')
    append(common / 'mainline.mk', f'PRODUCT_VENDOR_PROPERTIES += {name}=1048576')
    boot = common / 'mainline-boot/init.osprey.rc'
    text = boot.read_text()
    command = f'    setprop {name} 1048576\n'
    if command not in text:
        assert 'on early-init\n' in text
        boot.write_text(text.replace('on early-init\n', 'on early-init\n' + command, 1))
append(policy / 'property_contexts', 'vendor.display.vds_allow_hwc u:object_r:vendor_osprey_display_prop:s0 exact bool')
# Use the AOSP software effects shipped with mainline, not the old Qualcomm DSP config.
append(common / 'mainline.mk', 'PRODUCT_COPY_FILES += frameworks/av/media/libeffects/data/audio_effects.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_effects.xml')
append(policy / 'file_contexts', r'/(vendor|system/vendor)/bin/libcamera/softisp_ipa_proxy u:object_r:vendor_osprey_ipa_exec:s0')
append(policy / 'file_contexts', '/dev/block/mmcblk0p42 u:object_r:userdata_block_device:s0')
append(policy / 'file_contexts', '/dev/rfkill u:object_r:bt_device:s0')
append(common / 'mainline-boot/ueventd.osprey.rc', '/dev/rfkill 0660 bluetooth bluetooth')
append(common / 'mainline.mk', 'PRODUCT_SYSTEM_PROPERTIES += bluetooth.core.le.vendor_capabilities.enabled=false')
boot = common / 'mainline-boot/init.osprey.rc'
text = boot.read_text()
command = '    setprop bluetooth.core.le.vendor_capabilities.enabled false\n'
if command not in text:
    assert 'on early-init\n' in text
    boot.write_text(text.replace('on early-init\n', 'on early-init\n' + command, 1))
boot.write_text(boot.read_text().replace('''on post-fs
    restorecon /dev/rfkill
    chown bluetooth bluetooth /dev/rfkill
    chmod 0660 /dev/rfkill''', '').rstrip() + '\n')
for path, label in {
    '/devices/platform/soc@0/1b0ac00.camss/video4linux': 'vendor_sysfs_osprey_camera',
    '/devices/platform/soc@0/1b0c000.cci/i2c-3/3-0037/leds/osprey:flash': 'vendor_sysfs_osprey_flash',
    '/devices/platform/soc@0/1b0c000.cci/i2c-3/3-000c/video4linux': 'vendor_sysfs_osprey_camera',
    '/devices/platform/soc@0/1b0c000.cci/i2c-3/3-0010/video4linux': 'vendor_sysfs_osprey_camera',
    '/devices/platform/soc@0/1b0c000.cci/i2c-3/3-002d/video4linux': 'vendor_sysfs_osprey_camera',
    '/module/firmware_class/parameters/path': 'vendor_sysfs_osprey_firmware_path',
    '/bus/platform/drivers/simple-framebuffer/unbind': 'vendor_sysfs_osprey_framebuffer_unbind',
    '/class/backlight': 'vendor_sysfs_osprey_backlight_class',
    '/devices/platform/soc@0/7824900.mmc/mmc_host/mmc0/mmc0:0001/rev': 'sysfs_block',
    '/devices/platform/soc@0/7824900.mmc/mmc_host/mmc0/mmc0:0001/pre_eol_info': 'sysfs_block',
    '/devices/platform/soc@0/7824900.mmc/mmc_host/mmc0/mmc0:0001/life_time': 'sysfs_block',
}.items():
    append(policy / 'genfs_contexts', f'genfscon sysfs {path} u:object_r:{label}:s0')

rc = common / 'mainline-boot/init.osprey.rc'
text = rc.read_text()
if 'exec_start osprey-hardware' in text:
    commands = ['    insmod /vendor/lib/modules/fuse.ko',
        '    mkdir /config 0755 root root', '    mount configfs configfs /config',
        '    mkdir /dev/usb-ffs/adb 0770 shell shell',
        '    mkdir /config/usb_gadget/g1 0770 system system',
        '    mkdir /config/usb_gadget/g1/strings/0x409 0770 system system',
        '    mkdir /config/usb_gadget/g1/configs/b.1 0770 system system',
        '    mkdir /config/usb_gadget/g1/configs/b.1/strings/0x409 0770 system system',
        '    mkdir /config/usb_gadget/g1/functions/ffs.adb 0770 system system',
        '    write /config/usb_gadget/g1/idVendor 0x18d1',
        '    write /config/usb_gadget/g1/idProduct 0x4ee7',
        '    write /config/usb_gadget/g1/strings/0x409/manufacturer Motorola',
        '    write /config/usb_gadget/g1/strings/0x409/serialnumber ${ro.serialno}',
        '    write /config/usb_gadget/g1/strings/0x409/product "Moto G3 Android mainline"',
        '    write /config/usb_gadget/g1/configs/b.1/MaxPower 250']
    for function in ('mtp', 'ptp', 'adb'):
        if function != 'adb':
            commands += [f'    mkdir /config/usb_gadget/g1/functions/ffs.{function} 0770 system system',
                         f'    mkdir /dev/usb-ffs/{function} 0770 system mtp']
        uid, gid = (2000, 2000) if function == 'adb' else (1000, 1024)
        commands.append(f'    mount functionfs {function} /dev/usb-ffs/{function} uid={uid},gid={gid},rmode=0770,fmode=0660')
    commands += ['    setprop sys.usb.controller ci_hdrc.0',
        '    mount ext4 /dev/block/mmcblk0p1 /firmware ro noload',
        '    write /sys/module/firmware_class/parameters/path /vendor/firmware']
    modules = []
    for line in (common / 'mainline-boot/osprey-hardware.sh').read_text().splitlines():
        if line.startswith('load '):
            name, *options = line[5:].split()
            if name != 'fuse':
                modules.append((name, options))
        elif line.startswith('for name in ') and '; do load "$name"; done' in line:
            modules.extend((name, []) for name in line.split('for name in ')[1].split(';')[0].split())
    assert len(modules) > 50 and sum(name == 'msm' for name, _ in modules) == 1
    for name, options in modules:
        if name == 'msm':
            commands.append('    write /sys/bus/platform/drivers/simple-framebuffer/unbind 83200000.framebuffer')
        commands.append(f'    insmod /vendor/lib/modules/{name}.ko' + (' ' + ' '.join(options) if options else ''))
        if name == 'zram':
            commands += ['    wait /dev/block/zram0 10', '    restorecon /dev/block/zram0', '    swapon_all /vendor/etc/fstab.osprey']
    commands += ['    insmod /vendor/lib/modules/stml0xx-accel.ko',
        '    chown system system /sys/class/backlight/osprey-backlight/brightness',
        '    chmod 0660 /sys/class/backlight/osprey-backlight/brightness']
    text = text.replace('    exec_start osprey-hardware', '\n'.join(commands))
    text = re.sub(r'\nservice osprey-hardware .*?(?=\non fs)', '\n', text, flags=re.S)
    text = text.replace('setprop sys.usb.controller 78d9000.usb', 'setprop sys.usb.controller ci_hdrc.0')
    rc.write_text(text)
rc.write_text(rc.read_text().replace('    insmod ', '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod '))
rc.write_text(rc.read_text().replace(' /firmware ro noload\n',
    ' /firmware ro noload,context=u:object_r:vendor_osprey_firmware_file:s0\n'))
rc.write_text(rc.read_text().replace('noload,context=u:object_r:vendor_osprey_firmware_file:s0\n',
    'noload,context=u:object_r:vendor_osprey_firmware_file:s0,fscontext=u:object_r:vendor_osprey_firmware_fs:s0\n'))
rc.write_text(rc.read_text().replace('fscontext=u:object_r:labeledfs:s0',
    'fscontext=u:object_r:vendor_osprey_firmware_fs:s0'))
text = rc.read_text()
if '    restorecon /vendor/bin/libcamera/softisp_ipa_proxy' not in text:
    text = text.replace('on init\n', 'on init\n    restorecon /vendor/bin/libcamera/softisp_ipa_proxy\n', 1)
    rc.write_text(text)
fstab = common / 'mainline-boot/fstab.osprey'
append(fstab, '/dev/block/zram0 none swap defaults wait,zramsize=536870912')
modem = common / 'mainline-modem/osprey-modem.rc'
modem.write_text('''on post-fs-data
    mkdir /data/vendor/osprey-modem 0700 root root
    mkdir /data/vendor/osprey-modem/efs 0700 root root
    restorecon_recursive /data/vendor/osprey-modem
    restorecon_recursive /vendor/firmware
    symlink /dev/block/mmcblk0p19 /data/vendor/osprey-modem/efs/modemst1
    symlink /dev/block/mmcblk0p20 /data/vendor/osprey-modem/efs/modemst2
    symlink /dev/block/mmcblk0p23 /data/vendor/osprey-modem/efs/fsg
    symlink /dev/block/mmcblk0p24 /data/vendor/osprey-modem/efs/fsc
    insmod /vendor/lib/modules/qcom_memshare.ko
    insmod /vendor/lib/modules/qcom_q6v5.ko
    insmod /vendor/lib/modules/qcom_q6v5_mss.ko
    insmod /vendor/lib/modules/rpmsg_wwan_ctrl.ko

service vendor.osprey-modem /vendor/bin/osprey-rmtfs -r -P -o /data/vendor/osprey-modem/efs -s
    class late_start
    user root
    group root
''')
modem.write_text(modem.read_text().replace('    insmod ', '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod '))
print('Configured ISP isolation and ordered native hardware startup')
