from pathlib import Path
import json, os, subprocess, shutil

r = Path('/home/debian/osprey-port/linux-mainline-osprey')
out = Path('/home/debian/osprey-port/mainline-a16-out')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
tables = json.loads((w.parent.parent / 'mainline-probe/osprey-sensor-tables.json').read_text())['s5k3m2']['tables']
p = r / 'drivers/media/i2c/s5k3m2.c'
s = p.read_text()
assert 's5k3m2_stock_1928x1080' not in s
arrays = []
for address, width, height, scale in [('0x976c', 1920, 1080, 2), ('0x8fe8', 1280, 720, 3)]:
    table = next(t for t in tables if t['data_vaddr'] == address)
    regs = table['registers']
    values = {a: v for a, v, delay in regs}
    assert values[0x034c] == width and values[0x034e] == height
    assert values[0x0404] == scale * 16
    assert all(delay == 0 for a, v, delay in regs)
    # Four extra output pixels per side are consumed by Bayer interpolation.
    changes = {0x0344: values[0x0344] - 4 * scale,
               0x0348: values[0x0348] + 4 * scale,
               0x034c: width + 8}
    assert 0 <= changes[0x0344] < changes[0x0348] < 4208
    assert changes[0x0344] % 2 == 0 and (changes[0x0348] + 1) % 2 == 0
    name = f's5k3m2_stock_{width + 8}x{height}'
    lines = [f'\t{{ CCI_REG16(0x{a:04x}), 0x{changes.get(a, v):04x} }},' for a, v, delay in regs]
    arrays.append(f'/* Stock {width}x{height} mode with an 8-pixel Bayer guard, same clocks. */\n'
                  f'static const struct cci_reg_sequence {name}[] = {{\n' + '\n'.join(lines) + '\n};\n')
s = s.replace('static const struct s5k3m2_mode s5k3m2_supported_modes[] = {',
              '\n'.join(arrays) + '\nstatic const struct s5k3m2_mode s5k3m2_supported_modes[] = {')
start = s.index('static const struct s5k3m2_mode s5k3m2_supported_modes[] = {')
end = s.index('\n};', start)
modes = ''
for width, height in [(1928, 1080), (1288, 720)]:
    name = f's5k3m2_stock_{width}x{height}'
    modes += f'''\n\t{{
\t\t.width = {width},
\t\t.height = {height},
\t\t.hts = 0x11f0,
\t\t.vts = 0x0c76,
\t\t.exposure = 256,
\t\t.reg_list = {{
\t\t\t.regs = {name},
\t\t\t.num_regs = ARRAY_SIZE({name}),
\t\t}},
\t}},'''
s = s[:end] + modes + s[end:]
p.write_text(s)
clang = Path('/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin')
tools = Path('/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin')
env = dict(os.environ, PATH=str(clang) + ':' + os.environ['PATH'])
subprocess.run(['make', f'O={out}', 'ARCH=arm64', 'LLVM=1', '-j4',
                f'LEX={tools}/flex', f'YACC={tools}/bison', f'M4={tools}/m4',
                'modules'], cwd=r, env=env, check=True)
module = out / 'drivers/media/i2c/s5k3m2.ko'
subprocess.run(['modinfo', '-F', 'vermagic', str(module)], check=True)
shutil.copy2(module, w / 's5k3m2-video-modes.ko')
(w / 'camera-stock-video-modes.patch').write_bytes(subprocess.check_output(['git', '-C', str(r), 'diff', '--', 'drivers/media/i2c/s5k3m2.c']))
