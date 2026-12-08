"""Measure existing JPEG storage phases; always reinstall the normal APK."""
from pathlib import Path
import hashlib
import json
import re
import runpy
import subprocess
import time

perf = Path(__file__).resolve().parent
h = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = h['shell']
args = [h['adb'], '-s', 'ZY2223C9DZ']
baseline = perf / 'Camera2-before-io-timing.apk'
assert hashlib.sha256(baseline.read_bytes()).hexdigest() == '629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2'
log = perf / 'camera-storage-io-phases.log'
photos = []
try:
    shell('am force-stop com.android.camera2')
    subprocess.run(args + ['install', '-r', str(perf / 'Camera2-scoped.apk')], check=True, timeout=60)
    shell('am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
    for attempt in range(30):
        time.sleep(1)
        state = shell('dumpsys media.camera')
        if 'Device status: ACTIVE' in state and any(int(n) > 0 for n in re.findall(r'Frames produced: (\d+)', state)):
            break
    else:
        raise AssertionError('No active preview')
    with log.open('wb') as output:
        process = subprocess.Popen(args + ['logcat', '-v', 'threadtime', '-T', '1'], stdout=output, stderr=subprocess.STDOUT)
        try:
            for index in range(6):
                photo = h['take']('storage-timing-' + str(index))
                assert photo['size'] == (4152, 3120), photo
                photos.append(photo)
        finally:
            process.terminate()
            process.wait(timeout=10)
finally:
    (perf / 'camera-storage-io-photos.json').write_text(json.dumps(photos, indent=2))
    shell('am force-stop com.android.camera2')
    subprocess.run(args + ['install', '-r', str(baseline)], check=True, timeout=60)
text = log.read_text(errors='replace')
samples = [dict(zip(('bytes', 'open_ms', 'write_ms', 'close_ms', 'publish_ms'), map(int, row)))
           for row in re.findall(r'JPEG_IO bytes=(\d+) open-ms=(\d+) write-ms=(\d+) close-ms=(\d+) publish-ms=(\d+)', text)]
inserts = list(map(int, re.findall(r'JPEG_IO insert-ms=(\d+)', text)))
assert len(samples) == len(inserts) == len(photos) == 6, (samples, inserts, photos)
assert not any(term in text for term in ('FATAL EXCEPTION', 'Fatal signal'))
result = {'samples': samples, 'insert_ms': inserts, 'photos': photos,
          'normal_apk_restored': True}
(perf / 'camera-storage-io-phases.json').write_text(json.dumps(result, indent=2))
print(json.dumps(result, indent=2))
