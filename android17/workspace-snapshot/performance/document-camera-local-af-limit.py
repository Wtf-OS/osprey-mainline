from pathlib import Path
import difflib
perf=Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text().replace('    // Search the full range if the local peak is clipped or contrast collapses.', '    // shortcut: a local scan can miss a distant peak; continuous AF needs scene-change detection.')
p.write_text(s)
old=(perf/'simple-before-af-reopen.cpp').read_text()
(perf/'camera-af-reopen.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
