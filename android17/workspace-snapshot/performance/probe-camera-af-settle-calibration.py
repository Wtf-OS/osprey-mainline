"""Compare full startup AF scans and full-resolution detail on a fixed scene."""
from pathlib import Path
import json
import math
import re
import runpy
import subprocess
import sys
import time
from PIL import Image, ImageFilter, ImageStat

perf = Path(__file__).resolve().parent
h = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = h['shell']
label = sys.argv[1]
assert label in ('base', 'trial', 'confirm')

def detail(image):
    gray = image.convert('L')
    width, height = gray.size
    gray = gray.crop((width//4, height//4, width*3//4, height*3//4))
    gray.thumbnail((1024, 1024))
    mean = ImageStat.Stat(gray).mean[0]
    smooth = gray.filter(ImageFilter.GaussianBlur(1.0))
    width, height = smooth.size
    values = smooth.tobytes()
    energy = count = 0
    for y in range(2, height-2, 4):
        for x in range(2, width-2, 4):
            index = y*width+x
            dx = values[index+2] - values[index-2]
            dy = values[index+2*width] - values[index-2*width]
            energy += dx*dx + dy*dy
            count += 1
    return {'mean': mean, 'detail': energy / max(1, count) / max(1, mean*mean)}

# The metric must distinguish blurred edges and preserve linear brightness scaling.
edge = Image.new('L', (256, 256))
edge.paste(160, (128, 0, 256, 256))
assert detail(edge)['detail'] > detail(edge.filter(ImageFilter.GaussianBlur(8)))['detail'] * 1.5
assert abs(detail(edge.point(lambda value: value//2))['detail'] / detail(edge)['detail'] - 1) < 0.05

report = []
logpath = perf / f'camera-af-settle-cal-{label}.log'
with logpath.open('wb') as output:
    process = subprocess.Popen([h['adb'], '-s', 'ZY2223C9DZ', 'logcat', '-v', 'threadtime', '-T', '1'],
                               stdout=output, stderr=subprocess.STDOUT)
    try:
        for index in range(2 if label == 'confirm' else 3):
            marker = f'AFSettleCal: OPEN-{label}-{index}'
            shell(f'am force-stop com.android.camera2; log -t AFSettleCal OPEN-{label}-{index}; '
                  'am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
            for attempt in range(80):
                time.sleep(0.2)
                text = logpath.read_text(errors='replace')
                if marker not in text:
                    continue
                segment = text.split(marker, 1)[1]
                match = re.search(r'Osprey focus selected (\d+) settled contrast ([\d.e+-]+) scan contrast ([\d.e+-]+)', segment)
                if match:
                    break
            else:
                raise AssertionError('No completed startup AF scan: ' + marker)
            selected = {'position': int(match[1]), 'settled_contrast': float(match[2]),
                        'scan_contrast': float(match[3])}
            assert selected['settled_contrast'] > 0
            photo_label = f'af-settle-cal-{label}-{index}'
            photo = h['take'](photo_label)
            assert photo['size'] == (4152, 3120)
            with Image.open(perf / ('photo-exif-' + photo_label + '.jpg')) as image:
                image.load()
                metrics = detail(image)
            assert math.isfinite(metrics['detail']) and metrics['detail'] > 0
            report.append({'photo': photo, 'focus': selected, 'quality': metrics})
            print(label, index, selected, metrics, flush=True)
    finally:
        process.terminate()
        process.wait(timeout=10)
        (perf / f'camera-af-settle-cal-{label}.json').write_text(json.dumps(report, indent=2))
assert len(report) == (2 if label == 'confirm' else 3)
