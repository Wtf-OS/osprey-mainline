"""Exercise zoom and snapshot/stop ordering through the real camera UI."""
from pathlib import Path
import json
import re
import runpy
import subprocess
import time
import xml.etree.ElementTree as ET
from PIL import Image

perf = Path(__file__).resolve().parent
helpers = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = helpers['shell']
args = [helpers['adb'], '-s', 'ZY2223C9DZ']
movies_before = set(shell('ls /sdcard/Movies/VID_*.mp4 2>/dev/null || true').splitlines())
photos_before = set(shell('ls /sdcard/Pictures/IMG_*.jpg 2>/dev/null || true').splitlines())
shell('am force-stop com.android.camera2; input keyevent KEYCODE_WAKEUP; wm dismiss-keyguard; am start -a android.media.action.VIDEO_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
for attempt in range(30):
    time.sleep(1)
    preview = shell('dumpsys media.camera')
    if re.search(r'^\s+State: PREVIEW\s*$', preview, re.M) and any(
            int(count) > 0 for count in re.findall(r'Frames produced: (\d+)', preview)):
        break
else:
    raise AssertionError('Video preview did not start; do not tap a non-ready recorder')
for attempt in range(10):
    shell('uiautomator dump /data/local/tmp/reader-close-video-ready.xml')
    ui = ET.fromstring(shell('cat /data/local/tmp/reader-close-video-ready.xml'))
    shutter = [node for node in ui.iter('node') if
               node.attrib.get('resource-id') == 'com.android.camera2:id/shutter_button'
               and node.attrib.get('enabled') == 'true' and node.attrib.get('clickable') == 'true']
    if shutter:
        break
else:
    raise AssertionError('Recorder UI did not become ready')
with (perf / 'camera-reader-close-video-zoom-snapshot.log').open('wb') as output:
    logcat = subprocess.Popen(args + ['logcat', '-v', 'threadtime', '-T', '1'], stdout=output, stderr=subprocess.STDOUT)
    try:
        shell('input tap 360 1190')
        for attempt in range(10):
            time.sleep(0.5)
            recording = shell('dumpsys media.camera')
            if re.search(r'^\s+State: RECORD\s*$', recording, re.M):
                break
        else:
            (perf / 'camera-reader-close-recording-not-started.txt').write_text(recording)
            raise AssertionError('Shutter did not start recording; preserve diagnostic evidence')
        time.sleep(4)
        normal = shell('dumpsys media.camera')
        shell('sh /data/local/tmp/probe-camera-pinch.sh')
        time.sleep(3)
        zoomed = shell('dumpsys media.camera')
        shell('sh /data/local/tmp/probe-camera-pinch-inward.sh')
        time.sleep(3)
        shell('input tap 360 640; input keyevent KEYCODE_BACK')
        for attempt in range(15):
            time.sleep(1)
            movies = sorted(set(shell('ls /sdcard/Movies/VID_*.mp4 2>/dev/null || true').splitlines()) - movies_before)
            photos = sorted(set(shell('ls /sdcard/Pictures/IMG_*.jpg 2>/dev/null || true').splitlines()) - photos_before)
            if movies and photos:
                time.sleep(3)
                break
    finally:
        logcat.terminate()
        logcat.wait(timeout=10)
assert len(movies) == 1 and len(photos) == 1, (movies, photos)
movie = perf / 'video-reader-close-zoom-snapshot-stop.mp4'
photo = perf / 'photo-reader-close-video-zoom-snapshot.jpg'
for source, target in ((movies[0], movie), (photos[0], photo)):
    subprocess.run(args + ['pull', source, str(target)], check=True, timeout=30)
with Image.open(photo) as image:
    image.load()
    photo_size = image.size
info = json.loads(subprocess.check_output([r'C:\ffmpeg\bin\ffprobe.exe', '-v', 'error', '-count_frames', '-show_streams', '-of', 'json', str(movie)]))
assert {stream['codec_type'] for stream in info['streams']} == {'video', 'audio'}
subprocess.run([r'C:\ffmpeg\bin\ffmpeg.exe', '-v', 'error', '-i', str(movie), '-map', '0:v:0', '-map', '0:a:0', '-enc_time_base:v', 'demux', '-fps_mode:v', 'passthrough', '-f', 'null', '-'], check=True, timeout=40)
pattern = r'android\.scaler\.cropRegion[^\n]*\n\s*\[([^]]+)\]'
crops = {name: re.findall(pattern, dump) for name, dump in [('normal', normal), ('zoomed', zoomed)]}
normal_crops = [tuple(map(int, value.split())) for value in crops['normal']]
zoomed_crops = [tuple(map(int, value.split())) for value in crops['zoomed']]
assert any(len(before) == len(after) == 4 and 0 < after[2] * after[3] < before[2] * before[3]
           for before, after in zip(normal_crops, zoomed_crops)), crops
for name, dump in [('normal', normal), ('zoomed', zoomed)]:
    (perf / ('camera-reader-close-video-zoom-' + name + '.txt')).write_text(dump)
log = (perf / 'camera-reader-close-video-zoom-snapshot.log').read_text(errors='replace')
assert not any(term in log for term in ('FATAL EXCEPTION', 'Fatal signal', 'not part of this session'))
result = {'movie': movies[0], 'photo': photos[0], 'photo_size': photo_size, 'crops': crops, 'streams': info['streams']}
(perf / 'camera-reader-close-video-zoom-snapshot.json').write_text(json.dumps(result, indent=2))
print(json.dumps({'photo_size': photo_size, 'crops': crops, 'streams': [{key: stream.get(key) for key in ('codec_type', 'duration', 'nb_read_frames', 'width', 'height')} for stream in info['streams']]}, indent=2))

