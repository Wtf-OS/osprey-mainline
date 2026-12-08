"""Wire the missing BD65B60 backlight and upstream LineageOS TimeKeep."""
from pathlib import Path
import subprocess
import xml.etree.ElementTree as ET

port = Path.home() / 'osprey-port'
kernel = port / 'linux-mainline-osprey'
root = port / 'lineage'
perf = Path(__file__).resolve().parent
assert not (perf / 'backlight-timekeep/REJECTED.txt').exists(), 'Historical integration rejected; do not reapply it'
timekeep = root / 'hardware/sony/timekeep'
subprocess.run(['git', '-C', str(timekeep), 'config', 'core.autocrlf', 'false'], check=True)
for name in subprocess.check_output(['git', '-C', str(timekeep), 'ls-files', '-z']).decode().split('\0'):
    if name:
        path = timekeep / name
        data = path.read_bytes()
        assert b'\0' not in data, name
        if (path.is_relative_to(timekeep / 'sepolicy') or name == 'timekeep.rc') and b'\r\n' in data:
            path.write_bytes(data.replace(b'\r\n', b'\n'))

def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (str(path), old)
    path.write_text(text.replace(old, new))

driver = kernel / 'drivers/video/backlight/bd65b60.c'
assert not driver.exists()
driver.write_text('''// SPDX-License-Identifier: GPL-2.0-only
/* ROHM BD65B60; register programming follows Motorola's osprey driver. */
#include <linux/backlight.h>
#include <linux/i2c.h>
#include <linux/module.h>
#include <linux/regmap.h>

static int bd65b60_update(struct backlight_device *bl)
{
    struct regmap *map = bl_get_data(bl);
    int brightness = backlight_get_brightness(bl);
    int ret;

    /* ILED=0 still supplies 1/256 current: PON must also be cleared. */
    if (!brightness)
        return regmap_write(map, 0x0e, 0);
    /* The panel rail can reset the chip between display modesets. */
    ret = regmap_update_bits(map, 0x07, 0x20, 0x20);
    if (ret)
        return ret;
    ret = regmap_write(map, 0x05, brightness);
    if (ret)
        return ret;
    return regmap_write(map, 0x0e, 1);
}

static const struct backlight_ops bd65b60_ops = {
    .update_status = bd65b60_update,
};

static int bd65b60_probe(struct i2c_client *client)
{
    static const struct regmap_config config = {
        .reg_bits = 8, .val_bits = 8, .max_register = 0x0e,
    };
    struct backlight_properties props = {
        .type = BACKLIGHT_RAW, .max_brightness = 255,
        .brightness = 255, .power = BACKLIGHT_POWER_OFF,
    };
    struct backlight_device *bl;
    struct regmap *map;

    map = devm_regmap_init_i2c(client, &config);
    if (IS_ERR(map))
        return PTR_ERR(map);
    /* GPIO36 also powers the panel: defer I2C until its consumer enables it. */
    bl = devm_backlight_device_register(&client->dev, "osprey-led-backlight",
                                      &client->dev, map, &bd65b60_ops, &props);
    if (IS_ERR(bl))
        return PTR_ERR(bl);
    i2c_set_clientdata(client, bl);
    return 0;
}

static void bd65b60_shutdown(struct i2c_client *client)
{
    backlight_disable(i2c_get_clientdata(client));
}

static const struct of_device_id bd65b60_match[] = {
    { .compatible = "rohm,bd65b60" }, { }
};
MODULE_DEVICE_TABLE(of, bd65b60_match);
static const struct i2c_device_id bd65b60_ids[] = {
    { "bd65b60" }, { }
};
MODULE_DEVICE_TABLE(i2c, bd65b60_ids);
static struct i2c_driver bd65b60_driver = {
    .probe = bd65b60_probe,
    .shutdown = bd65b60_shutdown,
    .id_table = bd65b60_ids,
    .driver = { .name = "bd65b60", .of_match_table = bd65b60_match },
};
module_i2c_driver(bd65b60_driver);
MODULE_DESCRIPTION("ROHM BD65B60 backlight");
MODULE_LICENSE("GPL");
''')
kconfig = kernel / 'drivers/video/backlight/Kconfig'
replace(kconfig, 'if BACKLIGHT_CLASS_DEVICE\n', '''if BACKLIGHT_CLASS_DEVICE

config BACKLIGHT_BD65B60
    tristate "ROHM BD65B60 backlight"
    depends on I2C
    select REGMAP_I2C
    help
      Backlight LED driver used on Motorola Moto G 2015.
''')
with (kernel / 'drivers/video/backlight/Makefile').open('a') as f:
    f.write('\nobj-$(CONFIG_BACKLIGHT_BD65B60) += bd65b60.o\n')
panel = kernel / 'drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.c'
replace(panel, '\tbool prepared;', '\tstruct backlight_device *led_backlight;\n\tbool prepared;')
replace(panel, '\t/* Osprey uses one 8-bit DCS brightness byte, as in Motorola 3.10. */', '''	if (!brightness) {
		ret = backlight_disable(ctx->led_backlight);
		if (ret < 0)
			return ret;
	}

	/* Osprey uses one 8-bit DCS brightness byte, as in Motorola 3.10. */''')
replace(panel, '\treturn ret < 0 ? ret : 0;', '''	if (ret < 0)
		return ret;
	return brightness ? backlight_enable(ctx->led_backlight) : 0;''')
replace(panel, '\tctx->dsi = dsi;', '''	ctx->led_backlight = devm_of_find_backlight(dev);
	if (IS_ERR(ctx->led_backlight))
		return dev_err_probe(dev, PTR_ERR(ctx->led_backlight), "LED backlight unavailable\\n");
	if (!ctx->led_backlight)
		return dev_err_probe(dev, -ENODEV, "Missing LED backlight\\n");

	ctx->dsi = dsi;''')
dt = kernel / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
with dt.open('a') as f:
    f.write('''
&blsp_i2c1 {
 osprey_led_backlight: backlight@64 {
  compatible = "rohm,bd65b60";
  reg = <0x64>;
 };
};

&mdss_dsi0 {
 panel@0 { backlight = <&osprey_led_backlight>; };
};
''')
hardware = root / 'device/motorola/msm8916-common/mainline-boot/osprey-hardware.sh'
replace(hardware, 'load msm separate_gpu_kms=1', 'load bd65b60\nload msm separate_gpu_kms=1')
product = root / 'device/motorola/msm8916-common/mainline.mk'
with product.open('a') as f:
    f.write('\n# PM8916 RTC is read-only; preserve wall time using its battery-backed counter.\nPRODUCT_PACKAGES += TimeKeep\n')
board = root / 'device/motorola/osprey/BoardConfig.mk'
with board.open('a') as f:
    f.write('\ninclude hardware/sony/timekeep/sepolicy/SEPolicy.mk\n')
replace(root / 'hardware/sony/timekeep/sepolicy/vendor/seapp_contexts',
        'user=system seinfo=platform name=com.sony.timekeep domain=vendor_timekeep_app',
        'user=_app seinfo=platform name=com.sony.timekeep domain=vendor_timekeep_app type=app_data_file levelFrom=user')
native_policy = timekeep / 'sepolicy/vendor/vendor_timekeep.te'
replace(native_policy, 'type vendor_timekeep, domain;',
        'type vendor_timekeep_data_file, file_type, data_file_type;\n\ntype vendor_timekeep, domain;')
for kind in ('dir', 'file'):
    replace(native_policy, 'allow vendor_timekeep vendor_time_data_file:' + kind,
            'allow vendor_timekeep vendor_timekeep_data_file:' + kind)
app_policy = timekeep / 'sepolicy/vendor/vendor_timekeep_app.te'
replace(app_policy, 'allow vendor_timekeep_app vendor_time_data_file:dir search;\n', '')
replace(app_policy, 'allow vendor_timekeep_app vendor_time_data_file:file create_file_perms;\n', '')
with (timekeep / 'sepolicy/vendor/file_contexts').open('a') as f:
    f.write('\n/data/vendor/time(/.*)? u:object_r:vendor_timekeep_data_file:s0\n')
contexts = root / 'device/motorola/msm8916-common/mainline-boot/sepolicy/genfs_contexts'
with contexts.open('a') as f:
    f.write('\ngenfscon sysfs /devices/platform/soc@0/200f000.spmi/spmi-0/0-00/200f000.spmi:pmic@0:rtc@6000/rtc u:object_r:sysfs_rtc:s0\n')
manifest = root / '.repo/local_manifests/osprey-donor.xml'
tree = ET.parse(manifest)
assert not any(p.get('path') == 'hardware/sony/timekeep' for p in tree.getroot().findall('project'))
revision = subprocess.check_output(['git', '-C', str(root / 'hardware/sony/timekeep'), 'rev-parse', 'HEAD'], text=True).strip()
ET.SubElement(tree.getroot(), 'project', name='android_hardware_sony_timekeep',
              path='hardware/sony/timekeep', remote='lineage', revision=revision)
tree.write(manifest, encoding='UTF-8', xml_declaration=True)
subprocess.run([str(kernel / 'scripts/config'), '--file', str(port / 'mainline-a16-out/.config'),
                '--module', 'BACKLIGHT_BD65B60'], check=True)
config = perf.parent / 'kernel.config'
with config.open('a') as f:
    f.write('\nCONFIG_BACKLIGHT_BD65B60=m\n')
build = perf.parent / 'build-kernel.sh'
replace(build, 'make -C "$src" O="$out" ARCH=arm64 LLVM=1 olddefconfig',
        '"$src/scripts/config" --file "$out/.config" --module BACKLIGHT_BD65B60\nmake -C "$src" O="$out" ARCH=arm64 LLVM=1 olddefconfig')
assert 'backlight_disable(ctx->led_backlight)' in panel.read_text()
assert 'PRODUCT_PACKAGES += TimeKeep' in product.read_text()
print('Backlight source and TimeKeep product/policy/manifest integrated:', revision)
