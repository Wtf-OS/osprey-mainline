from pathlib import Path
import difflib
perf=Path(__file__).resolve().parent
p=Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
s=p.read_text()
baseline=(perf/'simple-before-af-noise.cpp').read_text()
import tempfile,subprocess
with tempfile.TemporaryDirectory() as d:
 t=Path(d)/'src/libcamera/pipeline/simple/simple.cpp';t.parent.mkdir(parents=True);t.write_text(baseline)
 subprocess.run(['patch','-p1','-i',str(perf/'camera-af-noise-diagnostic.patch')],cwd=d,check=True,stdout=subprocess.DEVNULL)
 assert t.read_text()==s,'Diagnostic source changed; do not overwrite'
s=baseline
(perf/'simple-before-af-brightness.cpp').write_text(s)
needle='    double focusPreviousScore_ = -1;'
assert s.count(needle)==1
s=s.replace(needle,needle+'\n    double focusBrightnessMean_ = 0;\n    unsigned int focusBrightnessSamples_ = 0;\n    uint64_t focusBrightnessDeadline_ = 0;')
for needle,prefix in [('            focusSettling_ = false;','            '),('            focusScanPosition_ = 0;','            '),('            data->focusSettling_ = false;','            data->')]:
 if needle.startswith('            data'):
  needle='            data->focusSettling_ = false;'
 assert s.count(needle)==1,(needle,s.count(needle))
 s=s.replace(needle,needle+'\n'+prefix+'focusBrightnessMean_ = 0;\n'+prefix+'focusBrightnessSamples_ = 0;\n'+prefix+'focusBrightnessDeadline_ = 0;')
needle='    const double score = gradient * count / std::max(1.0, light * light);'
assert s.count(needle)==1
s=s.replace(needle,(perf/'camera-af-brightness-guard.inc').read_text()+needle)
p.write_text(s)
(perf/'camera-af-brightness.patch').write_text(''.join(difflib.unified_diff(baseline.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
print('Diagnostic removed; bounded startup brightness guard added')
