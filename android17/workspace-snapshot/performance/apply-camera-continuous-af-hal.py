from pathlib import Path
import difflib

root = Path('/home/debian/osprey-port/libcamera-osprey')
perf = Path(__file__).resolve().parent
device = root/'src/android/camera_device.cpp'
capabilities = root/'src/android/camera_capabilities.cpp'
old_device, old_capabilities = device.read_text(), capabilities.read_text()
s, c = old_device, old_capabilities

def replace(text, before, after):
    assert text.count(before) == 1, before
    return text.replace(before, after)

s = replace(s, '''            if (*entry.data.u8 != ANDROID_CONTROL_AF_MODE_OFF &&
                *entry.data.u8 != ANDROID_CONTROL_AF_MODE_AUTO)
                return -EINVAL;
            controls.set(controls::AfMode, *entry.data.u8 == ANDROID_CONTROL_AF_MODE_OFF ?
                controls::AfModeManual : controls::AfModeAuto);''', '''            if (entry.count != 1)
                return -EINVAL;
            switch (*entry.data.u8) {
            case ANDROID_CONTROL_AF_MODE_OFF:
                controls.set(controls::AfMode, controls::AfModeManual);
                break;
            case ANDROID_CONTROL_AF_MODE_AUTO:
                controls.set(controls::AfMode, controls::AfModeAuto);
                break;
            case ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE:
                if (!camera_->controls().count(&controls::AfPause) ||
                    camera_->controls().at(&controls::AfMode).max().get<int32_t>() < controls::AfModeContinuous)
                    return -EINVAL;
                controls.set(controls::AfMode, controls::AfModeContinuous);
                break;
            default:
                return -EINVAL;
            }''')
s = replace(s, '''            if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_START)
                controls.set(controls::AfTrigger, controls::AfTriggerStart);
            else if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_CANCEL)
                controls.set(controls::AfTrigger, controls::AfTriggerCancel);''', '''            if (entry.count != 1)
                return -EINVAL;
            if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_START) {
                controls.set(controls::AfTrigger, controls::AfTriggerStart);
                if (camera_->controls().count(&controls::AfPause))
                    controls.set(controls::AfPause, controls::AfPauseDeferred);
            } else if (*entry.data.u8 == ANDROID_CONTROL_AF_TRIGGER_CANCEL) {
                controls.set(controls::AfTrigger, controls::AfTriggerCancel);
                if (camera_->controls().count(&controls::AfPause))
                    controls.set(controls::AfPause, controls::AfPauseResume);
            }''')
a = s.index('\tvalue = metadata.get(controls::AfMode).value_or(')
b = s.index('\n    if (camera_->controls().count(&controls::AfWindows)) {', a)
assert 'ANDROID_CONTROL_AF_TRIGGER_IDLE' in s[a:b]
s = s[:a] + '''    const int afMode = metadata.get(controls::AfMode).value_or(controls::AfModeManual);
    value = afMode == controls::AfModeAuto ? ANDROID_CONTROL_AF_MODE_AUTO :
        afMode == controls::AfModeContinuous ? ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE : ANDROID_CONTROL_AF_MODE_OFF;
    if (camera_->controls().count(&controls::AfMode) && settings.getEntry(ANDROID_CONTROL_AF_MODE, &entry) && entry.count == 1)
        value = *entry.data.u8;
    resultMetadata->addEntry(ANDROID_CONTROL_AF_MODE, value);
    const bool continuousAf = value == ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE;
    const bool lockedAf = metadata.get(controls::AfPauseState).value_or(controls::AfPauseStateRunning) == controls::AfPauseStatePaused;

    const bool autofocus = value != ANDROID_CONTROL_AF_MODE_OFF;
    value = ANDROID_CONTROL_AF_STATE_INACTIVE;
    if (autofocus) {
        const int state = metadata.get(controls::AfState).value_or(controls::AfStateIdle);
        if (continuousAf && !lockedAf) {
            switch (state) {
            case controls::AfStateScanning: value = ANDROID_CONTROL_AF_STATE_PASSIVE_SCAN; break;
            case controls::AfStateFocused: value = ANDROID_CONTROL_AF_STATE_PASSIVE_FOCUSED; break;
            case controls::AfStateFailed: value = ANDROID_CONTROL_AF_STATE_PASSIVE_UNFOCUSED; break;
            default: break;
            }
        } else {
            switch (state) {
            case controls::AfStateScanning: value = continuousAf ? ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED : ANDROID_CONTROL_AF_STATE_ACTIVE_SCAN; break;
            case controls::AfStateFocused: value = ANDROID_CONTROL_AF_STATE_FOCUSED_LOCKED; break;
            case controls::AfStateFailed: value = ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED; break;
            default: if (continuousAf && lockedAf) value = ANDROID_CONTROL_AF_STATE_NOT_FOCUSED_LOCKED; break;
            }
        }
    }
    resultMetadata->addEntry(ANDROID_CONTROL_AF_STATE, value);
    value = settings.getEntry(ANDROID_CONTROL_AF_TRIGGER, &entry) && entry.count == 1 ? *entry.data.u8 : uint8_t(ANDROID_CONTROL_AF_TRIGGER_IDLE);
    resultMetadata->addEntry(ANDROID_CONTROL_AF_TRIGGER, value);
''' + s[b:]
c = replace(c, '''	if (controlsInfo.count(&controls::AfMode))
		availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_AUTO);''', '''	if (controlsInfo.count(&controls::AfMode)) {
		availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_AUTO);
		if (controlsInfo.count(&controls::AfPause) &&
		    controlsInfo.at(&controls::AfMode).max().get<int32_t>() >= controls::AfModeContinuous)
			availableAfModes.push_back(ANDROID_CONTROL_AF_MODE_CONTINUOUS_PICTURE);
	}''')
for file, before, after in [(device, old_device, s), (capabilities, old_capabilities, c)]:
    checkpoint = perf/('continuous-af-before-' + file.name)
    assert not checkpoint.exists(), 'One-shot script'
    checkpoint.write_text(before)
patch = ''.join(''.join(difflib.unified_diff(before.splitlines(True), after.splitlines(True),
                fromfile='a/'+str(file.relative_to(root)), tofile='b/'+str(file.relative_to(root))))
                for file, before, after in [(device, old_device, s), (capabilities, old_capabilities, c)])
(perf/'camera-continuous-af-hal.patch').write_text(patch)
device.write_text(s)
capabilities.write_text(c)
print('Android CONTINUOUS_PICTURE, deferred lock/cancel and passive result mapping applied')
