from pathlib import Path
import difflib

root = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
path = root / 'src/libcamera/pipeline/simple/simple.cpp'
before = path.read_text()
s = before

def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

change('#include <algorithm>', '#include <algorithm>\n#include <cmath>')
change('\tvoid focusControls(const ControlList &controls);', '''	void focusControls(const ControlList &controls);
	void startFocusScan();
	bool focusNeedsScan(double score, double mean, uint64_t nowNs);''')
change('\tint focusMode_ = controls::AfModeAuto;', '''	int focusMode_ = controls::AfModeAuto;
	int focusPauseState_ = controls::AfPauseStateRunning;
	double focusReferenceScore_ = 0;
	double focusReferenceMean_ = 0;
	double focusMonitorMean_ = 0;
	unsigned int focusSceneSamples_ = 0;
	uint64_t focusMonitorAfter_ = 0;
	Rectangle focusReferenceWindow_;''')
change('map[&controls::AfMode] = ControlInfo(controls::AfModeManual, controls::AfModeAuto);', '''map[&controls::AfMode] = ControlInfo(controls::AfModeManual, controls::AfModeContinuous);
        map[&controls::AfPause] = ControlInfo(controls::AfPauseImmediate, controls::AfPauseResume, controls::AfPauseResume);''')
start = s.index('void SimpleCameraData::focusControls(')
end = s.index('\n}\n', start) + 2
old_controls = s[start:end]
a = old_controls.index('            focusLocal_ = focusState_')
b = old_controls.index('\n        }\n    }\n}', a)
scan = old_controls[a:b]
assert scan.count('focusValidAfter_ =') == 1
scan = scan.replace('focusValidAfter_ = uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + 150000000ULL;',
                    'focusValidAfter_ = std::max<uint64_t>(focusValidAfter_, uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + 150000000ULL);')
helper = '''void SimpleCameraData::startFocusScan()
{
    timespec monitorNow;
    clock_gettime(CLOCK_MONOTONIC, &monitorNow);
    focusMonitorAfter_ = uint64_t(monitorNow.tv_sec) * 1000000000ULL + monitorNow.tv_nsec + 2000000000ULL;
    focusSceneSamples_ = 0;
''' + scan + '''
}

bool SimpleCameraData::focusNeedsScan(double score, double mean, uint64_t nowNs)
{
    if (nowNs < focusMonitorAfter_)
        return false;
    focusMonitorAfter_ = nowNs + 250000000ULL;
    const bool stable = focusMonitorMean_ > 20 && std::abs(mean - focusMonitorMean_) <= focusMonitorMean_ * 0.1;
    focusMonitorMean_ = mean;
    if (mean <= 20 || score <= 0 || !std::isfinite(mean) || !std::isfinite(score)) {
        focusSceneSamples_ = 0;
        return false;
    }
    if (focusReferenceScore_ <= 0) {
        focusReferenceScore_ = score;
        focusReferenceMean_ = mean;
        focusReferenceWindow_ = focusWindow_;
    }
    // shortcut: contrast/luma changes approximate a scene change until motion/AE statistics are available.
    const bool changed = focusWindow_ != focusReferenceWindow_ ||
        score < focusReferenceScore_ * 0.65 || score > focusReferenceScore_ * 1.75 ||
        std::abs(mean - focusReferenceMean_) > focusReferenceMean_ * 0.3 ||
        focusState_ == controls::AfStateIdle || focusState_ == controls::AfStateFailed;
    focusSceneSamples_ = stable && changed ? focusSceneSamples_ + 1 : 0;
    if (focusSceneSamples_ < 3)
        return false;
    focusSceneSamples_ = 0;
    return true;
}

void SimpleCameraData::focusControls(const ControlList &ctrls)
{
    if (sensor_->model() != "s5k3m2" || !sensor_->focusLens())
        return;
    if (auto windows = ctrls.get(controls::AfWindows))
        focusWindow_ = windows->empty() ? Rectangle{} : (*windows)[0];
    if (auto mode = ctrls.get(controls::AfMode)) {
        if (*mode != focusMode_) {
            focusMode_ = *mode;
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateIdle;
            focusPauseState_ = controls::AfPauseStateRunning;
            focusReferenceScore_ = 0;
            if (focusMode_ == controls::AfModeContinuous)
                startFocusScan();
        }
    }
    if (focusMode_ == controls::AfModeContinuous) {
        const auto pause = ctrls.get(controls::AfPause);
        if (pause && *pause == controls::AfPauseResume)
            focusPauseState_ = controls::AfPauseStateRunning;
        if (focusPauseState_ == controls::AfPauseStateRunning && focusWindow_ != focusScanWindow_)
            startFocusScan();
        if (pause && *pause != controls::AfPauseResume && focusPauseState_ != controls::AfPauseStatePaused)
            focusPauseState_ = *pause == controls::AfPauseDeferred && focusScanPosition_ >= 0 ?
                controls::AfPauseStatePausing : controls::AfPauseStatePaused;
        return;
    }
    if (auto trigger = ctrls.get(controls::AfTrigger)) {
        if (*trigger == controls::AfTriggerCancel) {
            focusScanPosition_ = -1;
            focusState_ = controls::AfStateIdle;
        } else if (focusMode_ == controls::AfModeAuto && focusScanPosition_ < 0) {
            startFocusScan();
        }
    }
}'''
s = s[:start] + helper + s[end:]
change('''    if (focusScanPosition_ < 0)
        return;
    const StreamConfiguration &cfg''', '''    const bool monitoring = focusScanPosition_ < 0 && focusMode_ == controls::AfModeContinuous &&
                            focusPauseState_ == controls::AfPauseStateRunning;
    if ((focusScanPosition_ < 0 && !monitoring) || focusPauseState_ == controls::AfPauseStatePaused)
        return;
    const StreamConfiguration &cfg''')
change('''    if (buffer->metadata().timestamp < focusValidAfter_) {''', '''    if (monitoring && (nowNs < focusMonitorAfter_ || cfg.size.width * cfg.size.height > 2000000))
        return;
    if (!monitoring && buffer->metadata().timestamp < focusValidAfter_) {''')
a = s.index('    if (focusScanWindow_.width && focusScanWindow_.height) {', s.index('void SimpleCameraData::focusBuffer('))
b = s.index('\n    for (unsigned int row', a)
roi = s[a:b].replace('focusScanWindow_', 'measureWindow')
s = s[:a] + '    const Rectangle &measureWindow = monitoring ? focusWindow_ : focusScanWindow_;\n' + roi + s[b:]
change('''    const double score = gradient * count / std::max(1.0, light * light);
    if (focusSettling_) {''', '''    const double score = gradient * count / std::max(1.0, light * light);
    const double mean = light / std::max(1U, count);
    if (monitoring) {
        if (focusNeedsScan(score, mean, nowNs)) {
            if (focusWindow_ != focusReferenceWindow_ || score < focusReferenceScore_ * 0.35 ||
                score > focusReferenceScore_ * 1.75 || std::abs(mean - focusReferenceMean_) > focusReferenceMean_ * 0.3)
                focusState_ = controls::AfStateIdle;
            LOG(SimplePipeline, Info) << "Osprey continuous AF scene change contrast " << score << " mean-y " << mean;
            startFocusScan();
        }
        return;
    }
    if (focusSettling_) {''')
change('''        LOG(SimplePipeline, Info) << "Osprey focus selected "''', '''        focusReferenceScore_ = score;
        focusReferenceMean_ = mean;
        focusMonitorMean_ = mean;
        focusReferenceWindow_ = focusScanWindow_;
        focusMonitorAfter_ = nowNs + (focusState_ == controls::AfStateFocused ? 500000000ULL : 2000000000ULL);
        focusSceneSamples_ = 0;
        LOG(SimplePipeline, Info) << "Osprey focus selected "''')
change('focusState_ = focusBestScore_ > 0 ? controls::AfStateFocused : controls::AfStateFailed;',
       'focusState_ = focusBestScore_ > 0 && score >= focusBestScore_ * 0.8 ? controls::AfStateFocused : controls::AfStateFailed;')
change('''	focusBuffer(buffer);
	SimplePipelineHandler *pipe''', '''	const int previousFocusState = focusState_;
	focusBuffer(buffer);
	if (focusPauseState_ == controls::AfPauseStatePausing && focusScanPosition_ < 0)
		focusPauseState_ = controls::AfPauseStatePaused;
	if (focusState_ == controls::AfStateFailed && previousFocusState != controls::AfStateFailed) {
		timespec now;
		clock_gettime(CLOCK_MONOTONIC, &now);
		focusMonitorAfter_ = uint64_t(now.tv_sec) * 1000000000ULL + now.tv_nsec + 2000000000ULL;
	}
	SimplePipelineHandler *pipe''')
change('''		request->_d()->metadata().set(controls::AfMode, focusMode_);''', '''		request->_d()->metadata().set(controls::AfMode, focusMode_);
		request->_d()->metadata().set(controls::AfPauseState, focusPauseState_);''')
change('''    cameraData(camera)->focusState_ = controls::AfStateIdle;''', '''    SimpleCameraData *data = cameraData(camera);
    data->focusState_ = controls::AfStateIdle;
    data->focusMode_ = controls::AfModeAuto;
    data->focusPauseState_ = controls::AfPauseStateRunning;
    data->focusReferenceScore_ = 0;''')
change('''	data->focusMode_ = controls::AfModeAuto;
	data->focusState_ = controls::AfStateIdle;''', '''	if (!restoreFocus) {
		data->focusReferenceScore_ = 0;
		data->focusMonitorMean_ = 0;
	}
	data->focusSceneSamples_ = 0;
	data->focusMonitorAfter_ = 0;
	data->focusState_ = controls::AfStateIdle;''')
backup = perf / 'continuous-af-before-simple.cpp'
assert not backup.exists(), 'One-shot script'
backup.write_text(before)
(perf/'camera-continuous-af-backend.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), s.splitlines(True), fromfile='a/'+str(path.relative_to(root)), tofile='b/'+str(path.relative_to(root)))))
path.write_text(s)
print('Continuous AF backend applied; Android declaration/app integration not yet applied')
