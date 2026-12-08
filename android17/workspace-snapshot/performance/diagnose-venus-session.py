from pathlib import Path
import subprocess, os, shutil

r = Path('/home/debian/osprey-port/linux-mainline-osprey')
out = Path('/home/debian/osprey-port/mainline-a16-out')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p = r / 'drivers/media/platform/qcom/venus/venc.c'
s = p.read_text()
start = s.index('static int venc_init_session(')
end = s.index('\nstatic int venc_out_num_buffers', start)
block = s[start:end]
assert 'const char *stage' not in block
block = block.replace('\tint ret;\n', '\tint ret;\n\tconst char *stage = "session init";\n', 1)
block = block.replace('else if (ret)\n\t\treturn ret;', 'else if (ret) {\n\t\tdev_err(inst->core->dev, "encoder session init failed: %d\\n", ret);\n\t\treturn ret;\n\t}')
for call, stage in [('venus_helper_set_stride', 'stride'),
                    ('venus_helper_set_input_resolution', 'input resolution'),
                    ('venus_helper_set_output_resolution', 'output resolution'),
                    ('venus_helper_set_color_format', 'color format'),
                    ('venc_set_properties', 'encoder properties')]:
    old = '\tret = ' + call
    assert block.count(old) == 1
    block = block.replace(old, '\tstage = "' + stage + '";\n' + old, 1)
block = block.replace('deinit:\n', 'deinit:\n\tdev_err(inst->core->dev, "encoder %s failed: %d\\n", stage, ret);\n', 1)
s = s[:start] + block + s[end:]
old = '\treturn ret < 0 ? ret : 0;'
start = s.index('static int venc_pm_get(')
end = s.index('\nstatic int venc_pm_put', start)
block = s[start:end]
assert block.count(old) == 1
block = block.replace(old, '\tif (ret < 0)\n\t\tdev_err(core->dev, "encoder runtime resume failed: %d\\n", ret);\n' + old)
s = s[:start] + block + s[end:]
p.write_text(s)
clang = '/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin'
tools = Path('/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin')
env = dict(os.environ, PATH=clang + ':' + os.environ['PATH'])
subprocess.run(['make', f'O={out}', 'ARCH=arm64', 'LLVM=1', '-j4',
                f'LEX={tools}/flex', f'YACC={tools}/bison', f'M4={tools}/m4', 'modules'], cwd=r, env=env, check=True)
shutil.copy2(out / 'drivers/media/platform/qcom/venus/venus-enc.ko', w / 'venus-enc-diagnostic.ko')
(w / 'venus-session-diagnostic.patch').write_bytes(subprocess.check_output(['git', 'diff', '--', 'drivers/media/platform/qcom/venus/venc.c'], cwd=r))
