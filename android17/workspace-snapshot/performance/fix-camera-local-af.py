from pathlib import Path
import difflib
root=Path('/home/debian/osprey-port/libcamera-osprey')
p=root/'src/libcamera/pipeline/simple/simple.cpp';perf=Path(__file__).resolve().parent
old=p.read_text();s=old
needle='    bool focusSettling_ = false;';assert s.count(needle)==1
s=s.replace(needle,needle+'\n    bool focusLocal_ = false;\n    int focusStart_ = 0;\n    double focusPreviousScore_ = -1;')
needle='    if (auto windows = ctrls.get(controls::AfWindows))';assert s.count(needle)==1
s=s.replace(needle,'    const Rectangle previousWindow = focusWindow_;\n'+needle)
a=s.index('        } else if (focusMode_ == controls::AfModeAuto && focusScanPosition_ < 0) {')
b=s.index('            focusSettling_ = false;',a)
body='''        } else if (focusMode_ == controls::AfModeAuto && focusScanPosition_ < 0) {
            focusLocal_ = focusState_ == controls::AfStateFocused &&
                          focusBestScore_ > 0 && focusWindow_ == previousWindow;
            focusPreviousScore_ = focusBestScore_;
            focusStart_ = focusLocal_ ? std::max(0, focusBestPosition_ - 48) : 0;
            focusEnd_ = focusLocal_ ? std::min(511, focusBestPosition_ + 48) : 511;
            focusStep_ = focusLocal_ ? 16 : 64;
            if (sensor_->focusLens()->setFocusPosition(focusStart_)) {
                focusState_ = controls::AfStateFailed;
                return;
            }
            focusScanPosition_ = focusStart_;
            focusBestPosition_ = focusStart_;
            focusBestScore_ = -1;
'''
s=s[:a]+body+s[b:]
needle='''    if (focusScanPosition_ >= focusEnd_) {
        if (focusStep_ == 64) {''';assert s.count(needle)==1
s=s.replace(needle,'''    if (focusScanPosition_ >= focusEnd_) {
        // Search the full range if the local peak is clipped or contrast collapses.
        if (focusLocal_ &&
            ((focusBestPosition_ == focusStart_ && focusStart_ > 0) ||
             (focusBestPosition_ == focusEnd_ && focusEnd_ < 511) ||
             focusBestScore_ < focusPreviousScore_ * 0.8)) {
            focusLocal_ = false;
            focusStart_ = 0;
            focusScanPosition_ = 0;
            focusEnd_ = 511;
            focusStep_ = 64;
            focusBestPosition_ = 0;
            focusBestScore_ = -1;
        } else if (focusStep_ == 64) {''')
needle='\tdata->focusScanPosition_ = -1;\n    if (data->sensor_->model() == "s5k3m2"';assert s.count(needle)==1
s=s.replace(needle,'\tdata->focusScanPosition_ = -1;\n    data->focusLocal_ = false;\n    if (data->sensor_->model() == "s5k3m2"')
(perf/'simple-before-local-af.cpp').write_text(old);p.write_text(s)
(perf/'camera-local-af.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/libcamera/pipeline/simple/simple.cpp',tofile='b/src/libcamera/pipeline/simple/simple.cpp')))
print('Same-window local AF added with full-range fallback.')
