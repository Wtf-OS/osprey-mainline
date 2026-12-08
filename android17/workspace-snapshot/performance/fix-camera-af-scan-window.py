from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text()
s=s.replace('\tRectangle focusWindow_;','\tRectangle focusWindow_;\n    Rectangle focusScanWindow_;')
s=s.replace('    const Rectangle previousWindow = focusWindow_;\n','')
s=s.replace('focusBestScore_ > 0 && focusWindow_ == previousWindow;','focusBestScore_ > 0 && focusWindow_ == focusScanWindow_;')
s=s.replace('            focusPreviousScore_ = focusBestScore_;','            focusScanWindow_ = focusWindow_;\n            focusPreviousScore_ = focusBestScore_;')
a=s.index('void SimpleCameraData::focusBuffer(');b=s.index('\nvoid SimpleCameraData::conversionOutputDone',a)
s=s[:a]+s[a:b].replace('focusWindow_','focusScanWindow_')+s[b:]
needle='''            } else {
            data->focusScanPosition_ = 0;''';assert s.count(needle)==1
s=s.replace(needle,'''            } else {
            data->focusScanWindow_ = {};
            data->focusScanPosition_ = 0;''')
p.write_text(s)
old=(perf/'simple-before-local-af.cpp').read_text()
(perf/'camera-local-af.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
print('AF uses one frozen scan region and remembers the previous scan target.')
