from pathlib import Path

root = Path.home() / 'osprey-port/lineage'
common = root / 'device/motorola/msm8916-common'
policy = common / 'mainline-boot/sepolicy'
fc = policy / 'file_contexts'
text = fc.read_text()
text = text.replace('/dev/dri u:object_r:graphics_device:s0', '/dev/dri u:object_r:gpu_device:s0')
entries = {
    '/(vendor|system/vendor)/bin/osprey-rmtfs': 'vendor_osprey_rmtfs_exec',
    '/(vendor|system/vendor)/firmware(/.*)?': 'vendor_osprey_firmware_file',
    '/data/vendor/osprey-modem(/.*)?': 'vendor_osprey_rmtfs_data_file',
    '/dev/qcom_rmtfs_mem1': 'vendor_osprey_rmtfs_device',
    '/dev/block/mmcblk0p(19|20|23|24)': 'vendor_osprey_modem_block_device',
    '/dev/wwan0(qmi0|at[01])': 'radio_device',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.gnss-service\\.osprey': 'hal_gnss_default_exec',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.thermal-service\\.pixel': 'hal_thermal_default_exec',
    '/dev/dri': 'gpu_device',
    '/dev/dri/card[0-9]+': 'graphics_device',
    '/dev/dri/renderD[0-9]+': 'gpu_device',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.composer\\.hwc3-service\\.drm': 'hal_graphics_composer_default_exec',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.graphics\\.allocator-service\\.minigbm': 'hal_graphics_allocator_default_exec',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.sensors-service\\.osprey': 'hal_sensors_default_exec',
    '/(vendor|system/vendor)/bin/hw/android\\.hardware\\.radio-service\\.osprey': 'hal_radio_default_exec',
    '/system/vendor/odm/etc(/.*)?': 'vendor_configs_file',
}
for library in ['libgallium_dri', 'libglapi', 'libdrm', 'libminigbm_gralloc', 'libminigbm_gralloc_msm']:
    entries[f'/(vendor|system/vendor)/lib(64)?/{library}\\.so'] = 'same_process_hal_file'
for library in ['mapper.minigbm', 'gralloc.minigbm_msm']:
    entries[f'/(vendor|system/vendor)/lib(64)?/hw/{library.replace(".", r"\.")}\\.so'] = 'same_process_hal_file'
for name, label in {
    'odm_file_contexts': 'file_contexts_file',
    'odm_hwservice_contexts': 'hwservice_contexts_file',
    'odm_mac_permissions\\.xml': 'mac_perms_file',
    'odm_property_contexts': 'property_contexts_file',
    'odm_seapp_contexts': 'seapp_contexts_file',
    'odm_sepolicy\\.cil': 'sepolicy_file',
    'odm_service_contexts': 'vendor_service_contexts_file',
}.items():
    entries[f'/system/vendor/odm/etc/selinux/{name}'] = label
for path, label in entries.items():
    entry = f'{path} u:object_r:{label}:s0'
    if entry not in text:
        text += '\n' + entry + '\n'
fc.write_text(text)
genfs = policy / 'genfs_contexts'
text = genfs.read_text() if genfs.exists() else ''
entry = 'genfscon sysfs /devices/virtual/thermal u:object_r:sysfs_thermal:s0'
if entry not in text:
    text += '\n' + entry + '\n'
entry = 'genfscon sysfs /devices/platform/soc@0/1a00000.display-subsystem/1a98000.dsi/1a98000.dsi.0/backlight u:object_r:sysfs_leds:s0'
if entry not in text:
    text += '\n' + entry + '\n'
genfs.write_text(text)
hardware_labels = {
    '/devices/platform/soc@0/78b7000.spi/spi_master/spi0/spi0.0/' + name: 'vendor_sysfs_osprey_sensors'
    for name in ['accel_xyz', 'proximity', 'light_lux']
}
hardware_labels.update({
    '/devices/platform/soc@0/1c00000.gpu/uevent': 'sysfs_gpu',
    '/devices/platform/soc@0/1a00000.display-subsystem/1a01000.display-controller/uevent': 'sysfs_gpu',
    '/devices/platform/soc@0/78ba000.i2c/i2c-2/2-000c': 'vendor_sysfs_osprey_sensors',
    '/devices/platform/soc@0/78b5000.i2c/i2c-0/0-0036/power_supply': 'sysfs_batteryinfo',
    '/devices/platform/soc@0/78b5000.i2c/i2c-0/0-0036/power_supply/max170xx_battery/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/78b5000.i2c/i2c-0/0-006b/power_supply': 'sysfs_batteryinfo',
    '/devices/platform/soc@0/78b5000.i2c/i2c-0/0-006b/power_supply/fan54046_usb/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/78b5000.i2c/i2c-0/0-006b/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/78b7000.spi/spi_master/spi0/spi0.0/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/200f000.spmi/spmi-0/0-00/200f000.spmi:pmic@0:pon@800/200f000.spmi:pmic@0:pon@800:pwrkey/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/200f000.spmi/spmi-0/0-00/200f000.spmi:pmic@0:rtc@6000/wakeup': 'sysfs_wakeup',
    '/devices/platform/soc@0/200f000.spmi/spmi-0/0-00/200f000.spmi:pmic@0:rtc@6000/rtc/rtc0/alarmtimer.0.auto/wakeup': 'sysfs_wakeup',
    '/devices/platform/86700000.rmtfs': 'vendor_sysfs_osprey_rmtfs',
    '/devices/platform/soc@0/4080000.remoteproc': 'vendor_sysfs_osprey_remoteproc',
    '/devices/platform/soc@0/4080000.remoteproc/remoteproc/remoteproc1/state': 'vendor_sysfs_osprey_modem_state',
})
for path, label in hardware_labels.items():
    entry = f'genfscon sysfs {path} u:object_r:{label}:s0'
    if entry not in text:
        text += '\n' + entry + '\n'
genfs.write_text(text)
(policy / 'osprey_hardware.te').write_text('''# Labels are limited to the physical osprey devices in genfs_contexts.
type vendor_sysfs_osprey_sensors, fs_type, sysfs_type;
type vendor_sysfs_osprey_rmtfs, fs_type, sysfs_type;
type vendor_sysfs_osprey_remoteproc, fs_type, sysfs_type;
type vendor_sysfs_osprey_modem_state, fs_type, sysfs_type;
type vendor_osprey_rmtfs_device, dev_type;
type vendor_osprey_modem_block_device, dev_type;
type vendor_osprey_firmware_file, file_type, vendor_file_type;
type vendor_osprey_rmtfs_data_file, file_type, data_file_type;
type vendor_osprey_rmtfs, domain;
type vendor_osprey_rmtfs_exec, exec_type, vendor_file_type, file_type;
init_daemon_domain(vendor_osprey_rmtfs)

allow hal_sensors_default vendor_sysfs_osprey_sensors:dir r_dir_perms;
allow hal_sensors_default vendor_sysfs_osprey_sensors:file r_file_perms;
# AIDL FMQ uses the memfd-backed queue passed by SensorService.
allow hal_sensors_default system_server_tmpfs:file { read write getattr map };
allow { hal_radio_default hal_gnss_default } radio_device:chr_file { open read write getattr };
# libdrm enumerates card metadata; rendering still uses the render node.
allow { gpu_sphal_domain -isolated_app_all } graphics_device:chr_file getattr;

allow vendor_osprey_rmtfs self:qipcrtr_socket { create bind read write getattr getopt setopt };
allow vendor_osprey_rmtfs vendor_osprey_rmtfs_device:chr_file { open read write getattr map ioctl };
allow vendor_osprey_rmtfs vendor_sysfs_osprey_rmtfs:dir r_dir_perms;
allow vendor_osprey_rmtfs vendor_sysfs_osprey_rmtfs:file r_file_perms;
allow vendor_osprey_rmtfs vendor_sysfs_osprey_remoteproc:dir r_dir_perms;
allow vendor_osprey_rmtfs vendor_sysfs_osprey_remoteproc:file r_file_perms;
# Only modem start/stop needs a writable sysfs attribute.
allow vendor_osprey_rmtfs vendor_sysfs_osprey_modem_state:file { open write getattr };
allow vendor_osprey_rmtfs sysfs:dir r_dir_perms;
allow vendor_osprey_rmtfs sysfs:lnk_file r_file_perms;
allow vendor_osprey_rmtfs vendor_osprey_rmtfs_data_file:dir r_dir_perms;
allow vendor_osprey_rmtfs vendor_osprey_rmtfs_data_file:lnk_file r_file_perms;
# -r keeps EFS writes in RAM; never grant block-device writes.
allow vendor_osprey_rmtfs vendor_osprey_modem_block_device:blk_file { open read getattr };
allow kernel vendor_osprey_firmware_file:file r_file_perms;
allow kernel vendor_osprey_firmware_file:dir search;
allow kernel vendor_osprey_firmware_file:system firmware_load;
''')
(policy / 'hal_thermal_default.te').write_text('''# Pixel HAL reads mainline thermal zones; cooling remains owned by the kernel.
allow hal_thermal_default sysfs_thermal:dir r_dir_perms;
allow hal_thermal_default sysfs_thermal:file r_file_perms;
allow hal_thermal_default self:netlink_kobject_uevent_socket { create bind read getattr getopt setopt };
''')
(policy / 'hal_graphics_composer_default.te').write_text('''# DRM hotplug events and the panel backlight used by the mainline composer.
allow hal_graphics_composer_default self:netlink_kobject_uevent_socket { create bind read getattr getopt setopt };
allow hal_graphics_composer_default sysfs_leds:dir r_dir_perms;
allow hal_graphics_composer_default sysfs_leds:file rw_file_perms;
''')
for path in ['mainline-sensors/sensors-osprey.rc', 'mainline-modem/radio/radio.rc']:
    file = common / path
    text = file.read_text()
    assert text.count('    seclabel u:r:init:s0\n') <= 1
    file.write_text(text.replace('    seclabel u:r:init:s0\n', ''))
file = common / 'mainline-modem/osprey-modem.sh'
text = file.read_text()
line = 'restorecon -RF /vendor/firmware /vendor/bin/osprey-rmtfs "$ROOT"\n'
if line not in text:
    anchor = 'chmod 0700 "$ROOT" "$ROOT/efs"\n'
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor + line)
file.write_text(text)

file = root / 'system/sepolicy/private/service_contexts'
text = file.read_text()
line = 'mapper/minigbm u:object_r:hal_graphics_mapper_service:s0\n'
if line not in text:
    assert not any(x.split() and x.split()[0] == 'mapper/minigbm' for x in text.splitlines())
    text += '\n' + line
file.write_text(text)
file = root / 'external/iptables/iptables/xshared.c'
text = file.read_text()
old = '''	lock_file = getenv("XTABLES_LOCKFILE");
	if (lock_file == NULL || lock_file[0] == '\\0')
		lock_file = XT_LOCK_NAME;

	fd = open(lock_file, O_CREAT, 0600);'''
new = '''	lock_file = getenv("XTABLES_LOCKFILE");
	if (lock_file == NULL || lock_file[0] == '\\0') {
		/* Android installs this lock on the read-only system partition. */
		lock_file = XT_LOCK_NAME;
		fd = open(lock_file, O_RDONLY);
	} else {
		fd = open(lock_file, O_CREAT, 0600);
	}'''
if old in text:
    assert text.count(old) == 1
    text = text.replace(old, new)
else:
    assert new in text, 'Unexpected xtables lock implementation'
file.write_text(text)
print('Configured HAL domain transitions, DRM/dma-heap, thermal and nested ODM labels')
file = root / 'system/sepolicy/build/soong/service_fuzzer_bindings.go'
text = file.read_text()
line = '\t\t"mapper/minigbm": EXCEPTION_NO_FUZZER,\n'
if line not in text:
    anchor = next(x for x in text.splitlines(keepends=True)
                  if '"android.hardware.graphics.allocator.IAllocator/default"' in x)
    assert text.count(anchor) == 1
    text = text.replace(anchor, anchor +
                        '\t\t// Native passthrough library; no Binder service implementation.\n' + line)
file.write_text(text)

# These vendor options are read by framework processes as well as vendor HALs.
file = policy / 'osprey_hardware.te'
with file.open('a') as stream:
    stream.write('''
vendor_restricted_prop(vendor_osprey_minigbm_prop)
vendor_restricted_prop(vendor_osprey_bpf_prop)
get_prop({ gpu_sphal_domain -isolated_app_all }, vendor_osprey_minigbm_prop)
get_prop({ bpfloader netd }, vendor_osprey_bpf_prop)
set_prop(vendor_init, vendor_osprey_minigbm_prop)
set_prop(vendor_init, vendor_osprey_bpf_prop)
''')
file = policy / 'property_contexts'
text = file.read_text() if file.exists() else ''
for entry in [
    'vendor.minigbm.debug u:object_r:vendor_osprey_minigbm_prop:s0 exact string',
    'ro.vendor.osprey.mainline_bpf_compat u:object_r:vendor_osprey_bpf_prop:s0 exact bool',
]:
    if entry not in text:
        text += entry + '\n'
file.write_text(text)
file = root / 'system/sepolicy/private/mediacodeclist_generator.te'
text = file.read_text()
line = 'get_prop(mediacodeclist_generator, media_config_prop)\n'
if line not in text:
    text += '\n# Codec discovery reads the platform media configuration.\n' + line
file.write_text(text)

# Apply the remaining mainline hardening after the base policy is generated.
import runpy
runpy.run_path(str(Path(__file__).with_name('finish-selinux.py')))
