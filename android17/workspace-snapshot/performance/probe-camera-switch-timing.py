from pathlib import Path
import json
import runpy
import subprocess
import time

perf = Path(__file__).resolve().parent
helpers = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = helpers['shell']
shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA')
time.sleep(9)
results = []
with (perf / 'camera-switch-timing-device.log').open('wb') as output:
    process = subprocess.Popen([helpers['adb'], '-s', 'ZY2223C9DZ', 'logcat', '-v', 'threadtime', '-T', '1'], stdout=output, stderr=subprocess.STDOUT)
    try:
        for index in range(4):
            results.append(helpers['take']('switch-timing-' + str(index)))
    finally:
        process.terminate()
        process.wait(timeout=10)
        (perf / 'camera-switch-timing-device.json').write_text(json.dumps(results, indent=2))
assert len(results) == 4 and all(result['size'] == (4152, 3120) for result in results)
log = (perf / 'camera-switch-timing-device.log').read_text(errors='replace')
assert not any(term in log for term in ('FATAL EXCEPTION', 'Fatal signal', 'not part of this session'))
for line in log.splitlines():
    if any(term in line for term in ('Switch configure', 'Switch start', 'Switch stop', 'JPEG save completed', 'Preview session ready after capture')):
        print(line)
