"""Compare complete real-camera captures; keeps photos and full logs."""
from pathlib import Path
import json
import runpy
import re
import subprocess
import sys
import time

perf = Path(__file__).resolve().parent
assert len(sys.argv) == 2 and re.fullmatch(r'[a-z0-9-]{1,40}', sys.argv[1])
label = 'raw64-live-' + sys.argv[1]
h = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = h['shell']
# A running provider PID does not mean CameraService has enumerated both cameras yet.
deadline = time.monotonic() + 30
while True:
    camera_state = shell('dumpsys media.camera')
    if 'Number of camera devices: 2' in camera_state.splitlines():
        break
    assert time.monotonic() < deadline, 'Camera enumeration did not become ready'
    time.sleep(1)
shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA')
time.sleep(8)
results = []
with (perf / ('camera-' + label + '.log')).open('wb') as output:
    process = subprocess.Popen([h['adb'], '-s', 'ZY2223C9DZ', 'logcat', '-v', 'threadtime', '-T', '1'],
                               stdout=output, stderr=subprocess.STDOUT)
    try:
        for index in range(3):
            result = h['take'](label + '-' + str(index))
            assert result['size'] == (4152, 3120), result
            results.append(result)
            time.sleep(2)
    finally:
        process.terminate()
        process.wait(timeout=10)
        (perf / ('camera-' + label + '.json')).write_text(json.dumps(results, indent=2))
log = (perf / ('camera-' + label + '.log')).read_text(errors='replace')
assert len(results) == 3
assert not any(term in log for term in ('FATAL EXCEPTION', 'Fatal signal', 'not part of this session'))
for line in log.splitlines():
    if any(term in line for term in ('RAW64', 'JPEG save completed', 'Preview session ready after capture', 'avc: denied')):
        print(line)
