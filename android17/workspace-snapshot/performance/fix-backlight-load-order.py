"""Integrate the deferred LED probe into both actual init and fallback startup."""
from pathlib import Path
import subprocess

port = Path.home() / 'osprey-port'
kernel = port / 'linux-mainline-osprey'
common = port / 'lineage/device/motorola/msm8916-common/mainline-boot'
here = Path(__file__).resolve().parent
driver = (kernel / 'drivers/video/backlight/bd65b60.c').read_text()
probe = driver.split('static int bd65b60_probe', 1)[1].split('static void bd65b60_shutdown', 1)[0]
assert 'regmap_write(' not in probe and 'regmap_update_bits(' not in probe
assert 'backlight_update_status(' not in probe
subprocess.run(['git', '-C', str(kernel), 'apply', '--check', str(here / 'backlight-regression-rejected.patch')], check=True)
subprocess.run(['git', '-C', str(kernel), 'apply', str(here / 'backlight-regression-rejected.patch')], check=True)
dt = kernel / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
text = dt.read_text()
assert 'osprey_led_backlight' not in text
dt.write_text(text + '''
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
init = common / 'init.osprey.rc'
text = init.read_text()
marker = '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod /vendor/lib/modules/panel-motorola-osprey-inx.ko'
assert text.count(marker) == 1 and 'bd65b60.ko' not in text
text = text.replace(marker, '    exec u:r:vendor_modprobe:s0 root root -- /vendor/bin/insmod /vendor/lib/modules/bd65b60.ko\n' + marker)
assert text.index('bd65b60.ko') < text.index('panel-motorola-osprey-inx.ko') < text.index('simple-framebuffer/unbind')
init.write_text(text)
hardware = common / 'osprey-hardware.sh'
text = hardware.read_text()
marker = 'for name in drm_exec drm_gpuvm'
assert text.count(marker) == 1 and 'load bd65b60' not in text
hardware.write_text(text.replace(marker, 'load bd65b60\n' + marker))
print('Actual init and fallback startup load the LED before panel and framebuffer handoff.')
