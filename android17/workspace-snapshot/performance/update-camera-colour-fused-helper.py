from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
s=p.read_text();a=s.index('// shortcut: saturation is uncalibrated;');b=s.index('static int colourToNv12(',a)
helper=(perf/'camera-colour-nv12-fused.inc').read_text();x=helper.index('static uint8x8x4_t correctColour8')
helper=helper[:x]+'#if defined(__ARM_NEON)\n'+helper[x:]+'#endif\n\n'
s=s[:a]+helper+s[b:];p.write_text(s)
old=(perf/'debayer-before-colour-fused.cpp').read_text()
(perf/'camera-colour-nv12-fused.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
