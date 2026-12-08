from pathlib import Path
import re

r = Path('/home/debian/osprey-port/linux-mainline-osprey')
p = r / 'drivers/media/i2c/s5k3m2.c'
s = p.read_text()
for old_width, height, scale in [(1928, 1080, 2), (1288, 720, 3)]:
    name = f's5k3m2_stock_{old_width}x{height}'
    start = s.index('static const struct cci_reg_sequence ' + name)
    end = s.index('\n};', start)
    block = s[start:end]
    for reg, delta in [(0x0344, -4 * scale), (0x0348, 4 * scale), (0x034c, 8)]:
        pattern = rf'(CCI_REG16\(0x{reg:04x}\), )0x([0-9a-f]+)'
        assert len(re.findall(pattern, block)) == 1
        block = re.sub(pattern, lambda m: m[1] + f'0x{int(m[2], 16) + delta:04x}', block)
    s = s[:start] + block + s[end:]
    s = s.replace(name, f's5k3m2_stock_{old_width + 8}x{height}')
    s = s.replace(f'.width = {old_width},', f'.width = {old_width + 8},')
s = s.replace('with an 8-pixel Bayer guard', 'with a 16-pixel Bayer guard')
assert '.width = 1296,' in s and '.width = 1936,' in s
p.write_text(s)
helper = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/add-camera-stock-video-modes.py').read_text()
exec('from pathlib import Path\nimport os, subprocess, shutil\n' + helper[helper.index('clang = Path'):], {'r': r, 'out': Path('/home/debian/osprey-port/mainline-a16-out'), 'w': Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')})
