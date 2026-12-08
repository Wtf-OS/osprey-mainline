from pathlib import Path
import subprocess, shutil, os

r = Path('/home/debian/osprey-port/linux-mainline-osprey')
out = Path('/home/debian/osprey-port/mainline-a16-out')
w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p = r / 'drivers/media/platform/qcom/venus/venc.c'
s = p.read_text()
start = s.index('\t\tptype = HFI_PROPERTY_PARAM_VENC_H264_TRANSFORM_8X8;')
end = s.index('\n\n\t\tif (ctr->layer_bitrate)', start)
block = s[start:end]
assert 'hfi_session_set_property' in block and 'IS_V4' not in block
wrapped = '\t\t/* The 8x8-transform property exists only in HFI 4.x/6.x. */\n'
wrapped += '\t\tif (IS_V4(inst->core) || IS_V6(inst->core)) {\n'
wrapped += '\n'.join('\t' + line if line else line for line in block.splitlines()) + '\n\t\t}'
s = s[:start] + wrapped + s[end:]
p.write_text(s)
p = r / 'drivers/media/platform/qcom/venus/venc_ctrls.c'
s = p.read_text()
old = '\tv4l2_ctrl_new_std(&inst->ctrl_handler, &venc_ctrl_ops,\n\t\t\t  V4L2_CID_MPEG_VIDEO_H264_8X8_TRANSFORM, 0, 1, 1, 1);'
assert s.count(old) == 1
s = s.replace(old, '\tif (IS_V4(inst->core) || IS_V6(inst->core))\n' + '\n'.join('\t' + line for line in old.splitlines()), 1)
p.write_text(s)
cmds = (r / 'drivers/media/platform/qcom/venus/hfi_cmds.c').read_text()
assert 'HFI_PROPERTY_PARAM_VENC_H264_TRANSFORM_8X8' not in cmds[cmds.index('static int pkt_session_set_property_1x'):cmds.index('pkt_session_set_property_4xx')]
clang = '/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin'
tools = Path('/home/debian/osprey-port/lineage/prebuilts/build-tools/linux-x86/bin')
subprocess.run(['make', f'O={out}', 'ARCH=arm64', 'LLVM=1', '-j4',
                f'LEX={tools}/flex', f'YACC={tools}/bison', f'M4={tools}/m4', 'modules'],
               cwd=r, env=dict(os.environ, PATH=clang + ':' + os.environ['PATH']), check=True)
shutil.copy2(out / 'drivers/media/platform/qcom/venus/venus-enc.ko', w / 'venus-enc-hfi1.ko')
(w / 'venus-hfi1-transform.patch').write_bytes(subprocess.check_output(['git', 'diff', '--',
    'drivers/media/platform/qcom/venus/venc.c', 'drivers/media/platform/qcom/venus/venc_ctrls.c'], cwd=r))
