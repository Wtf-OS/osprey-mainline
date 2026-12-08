from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp')
old=p.read_text();a=old.index('#define STORE_PIXEL(');b=old.index('\n/*',a)
s=old[:a]+(perf/'camera-packed-store-macro.txt').read_text()+old[b:]
s=s.replace('#include <algorithm>','#include <algorithm>\n#include <cstring>')
(perf/'debayer-before-packed-store.cpp').write_text(old);p.write_text(s)
(perf/'camera-packed-store-rejected.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/software_isp/debayer_cpu.cpp',tofile='b/src/libcamera/software_isp/debayer_cpu.cpp')))
