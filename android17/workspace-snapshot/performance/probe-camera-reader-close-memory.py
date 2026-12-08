"""Observe repeated full-resolution capture/close without killing the app process."""
from pathlib import Path
import json
import re
import runpy
import time

perf = Path(__file__).resolve().parent
helpers = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = helpers['shell']
report = []
try:
    for cycle in range(5):
        shell('input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
        for attempt in range(30):
            time.sleep(1)
            state = shell('dumpsys media.camera')
            if ('Device status: ACTIVE' in state and any(int(n) > 0 for n in
                    re.findall(r'Frames produced: (\d+)', state))):
                break
        else:
            (perf / 'camera-reader-close-memory-no-preview.txt').write_text(state)
            raise AssertionError('No active Camera2 preview; see saved dump')
        photo = helpers['take']('reader-close-memory-' + str(cycle))
        assert photo['size'] == (4152, 3120), photo
        shell('input keyevent KEYCODE_BACK')
        time.sleep(3)
        memory = shell('dumpsys meminfo com.android.camera2; cat /proc/meminfo; dumpsys media.camera')
        report.append({'cycle': cycle, 'photo': photo, 'memory_after_close': memory,
                       'pid': shell('pidof com.android.camera2').strip()})
        print('closed cycle', cycle, flush=True)
finally:
    (perf / 'camera-reader-close-memory-series.json').write_text(json.dumps(report, indent=2))
assert len(report) == 5

