from pathlib import Path
import json
import re
import runpy
import subprocess
import sys
import time

perf = Path(__file__).resolve().parent
label = sys.argv[1]
assert re.fullmatch(r'[a-z0-9-]+', label)
assert not (perf / ('camera-worker-' + label + '.json')).exists()
probe = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = probe['shell']
start = shell('date "+%m-%d %H:%M:%S.000"').strip()
assert re.fullmatch(r'\d\d-\d\d \d\d:\d\d:\d\d\.000', start), start
log_file = (perf / ('camera-worker-' + label + '.log')).open('wb')
logger = subprocess.Popen([probe['adb'], '-s', 'ZY2223C9DZ', 'logcat', '-v', 'threadtime',
                           '-T', start, 'libcamera:I', 'CAM_OneCameraImpl2:V', 'AndroidRuntime:E', '*:S'],
                          stdout=log_file, stderr=subprocess.STDOUT)
original = None
results = []
try:
    shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
    time.sleep(9)
    original = probe['panel']()['flash_toggle_button']
    probe['flash']('Lampa wyłączona')
    for i in range(3):
        photo = probe['take']('worker-' + label + '-' + str(i + 1))
        results.append(photo)
        assert photo['size'] == (4152, 3120), photo
        time.sleep(2)
finally:
    try:
        if original is not None:
            probe['flash'](original)
    finally:
        logger.terminate()
        logger.wait(timeout=10)
        log_file.close()
    log = (perf / ('camera-worker-' + label + '.log')).read_text(errors='replace')
    report = {'start': start, 'photos': results,
              'preview_ms': [int(x) for x in re.findall(r'Preview session ready after capture in (\d+) ms', log)],
              'save_ms': [int(x) for x in re.findall(r'JPEG save completed in (\d+) ms', log)],
              'isp_us': [int(x) for x in re.findall(r'Osprey still ISP wall us (\d+)', log)]}
    (perf / ('camera-worker-' + label + '.json')).write_text(json.dumps(report, indent=2))
assert len(results) == 3
assert len(report['preview_ms']) == 3 and len(report['save_ms']) == 3, report
assert not any(x in log for x in ('FATAL EXCEPTION', 'not part of this session', 'Could not access camera'))
print(json.dumps(report), flush=True)
