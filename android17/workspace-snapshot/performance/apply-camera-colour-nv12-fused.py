from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
old=p.read_text();a=old.index('static int colourToNv12(');b=old.index('\nstatic void smoothLumaRow',a)
assert 'correctColour8' not in old
checkpoint=perf/'debayer-before-colour-fused.cpp'
assert not checkpoint.exists() or checkpoint.read_text()==old
body=old[a:b]
x=body.index('\t// shortcut: saturation is uncalibrated;');y=body.index('\t// Keep corrected RGB rows hot',x)
body=body[:x]+'''#if defined(__ARM_NEON)
    if (!(width & 7) && rgbStride / 4 >= width && yStride >= width && uvStride >= width)
        return colourToNv12Fused(rgb, rgbStride, y, yStride, uv, uvStride, width, height);
#endif

'''+body[y:]
body=body.replace('matrix, width, rows','colourMatrix, width, rows')
helper=(perf/'camera-colour-nv12-fused.inc').read_text();boundary=helper.index('static uint8x8x4_t correctColour8')
helper=helper[:boundary]+'#if defined(__ARM_NEON)\n'+helper[boundary:]+'#endif\n\n'
s=old[:a]+helper+body+old[b:]
(perf/'debayer-before-colour-fused.cpp').write_text(old)
p.write_text(s)
(perf/'camera-colour-nv12-fused.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
