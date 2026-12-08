"""Withdraw the failed panel/LED probe dependency; retain unrelated DSI fixes."""
from pathlib import Path
import subprocess

port = Path.home() / 'osprey-port'
kernel = port / 'linux-mainline-osprey'
relative = 'drivers/gpu/drm/panel/msm8916-generated/panel-motorola-osprey-inx.c'
panel = kernel / relative
baseline = subprocess.check_output(['git', '-C', str(kernel), 'show', 'HEAD:' + relative])
current = panel.read_bytes()
assert b'led_backlight' in current and b'led_backlight' not in baseline
assert b'8-bit DCS brightness byte' in baseline and b'prepared' in baseline
evidence = Path(__file__).resolve().parent / 'backlight-regression-rejected.patch'
evidence.write_bytes(subprocess.check_output(['git', '-C', str(kernel), 'diff', '--', relative]))
panel.write_bytes(baseline)

dt = kernel / 'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dts'
text = dt.read_text()
addition = '''&blsp_i2c1 {
 osprey_led_backlight: backlight@64 {
  compatible = "rohm,bd65b60";
  reg = <0x64>;
 };
};

&mdss_dsi0 {
 panel@0 { backlight = <&osprey_led_backlight>; };
};'''
assert text.count(addition) == 1
dt.write_text(text.replace(addition, '').rstrip() + '\n')
hardware = port / 'lineage/device/motorola/msm8916-common/mainline-boot/osprey-hardware.sh'
text = hardware.read_text()
assert text.count('load bd65b60\n') == 1
hardware.write_text(text.replace('load bd65b60\n', ''))
print('Removed the failed dependency; TimeKeep and previous DSI fixes retained.')
