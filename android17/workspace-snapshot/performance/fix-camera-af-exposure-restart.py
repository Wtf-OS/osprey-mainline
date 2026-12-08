from pathlib import Path
import difflib

perf = Path(__file__).resolve().parent
p = Path('/home/debian/osprey-port/libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp')
before = p.read_text()
s = before

def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

change('\tvoid startFocusScan();', '\tvoid startFocusScan(bool preserveWindow = false);')
change('\tdouble focusReferenceScore_ = 0;', '\tdouble focusReferenceScore_ = 0;\n\tdouble focusScanMean_ = 0;\n\tunsigned int focusExposureRestarts_ = 0;')
change('void SimpleCameraData::startFocusScan()', 'void SimpleCameraData::startFocusScan(bool preserveWindow)')
change('''    focusSceneSamples_ = 0;
            focusLocal_''', '''    focusSceneSamples_ = 0;
    focusScanMean_ = 0;
    if (preserveWindow) {
        if (++focusExposureRestarts_ > 2) {
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateFailed;
            focusSettling_ = false;
            return;
        }
    } else {
        focusExposureRestarts_ = 0;
    }
            focusLocal_''')
change('''            focusScanWindow_ = focusWindow_;
            focusPreviousScore_''', '''            if (!preserveWindow) focusScanWindow_ = focusWindow_;
            focusPreviousScore_''')
change('''    if (focusSettling_) {
        focusScanPosition_''', '''    if (!focusScanMean_)
        focusScanMean_ = mean;
    if (mean <= 20 || std::abs(mean - focusScanMean_) > focusScanMean_ * 0.2) {
        LOG(SimplePipeline, Info) << "Osprey AF exposure changed from " << focusScanMean_ << " to " << mean;
        startFocusScan(true);
        return;
    }
    if (focusSettling_) {
        focusScanPosition_''')
change('''            data->focusBrightnessMean_ = 0;''', '''            data->focusScanMean_ = 0;
            data->focusExposureRestarts_ = 0;
            data->focusBrightnessMean_ = 0;''')
backup = perf/'continuous-af-before-exposure-restart-simple.cpp'
assert not backup.exists(), 'One-shot script'
backup.write_text(before)
(perf/'camera-af-exposure-restart.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True),s.splitlines(True),
            fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
p.write_text(s)
