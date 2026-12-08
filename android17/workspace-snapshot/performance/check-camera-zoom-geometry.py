from pathlib import Path
import json
import re
import subprocess
import sys

perf = Path(__file__).resolve().parent
label = sys.argv[1]
assert re.fullmatch(r'[a-z0-9-]+', label)
log = (perf / ('camera-' + label + '-device.log')).read_text(errors='replace')
crops = [tuple(map(int, row)) for row in re.findall(
    r'Photo rendered crop=\((\d+), (\d+)\)/(\d+)x(\d+) full=\(0, 0\)/(\d+)x(\d+)', log)]
assert len(crops) == 4, crops
x, y, width, height, full_width, full_height = crops[1]
assert crops[0] == (0, 0, full_width, full_height, full_width, full_height)
assert 0 <= x < full_width and 0 <= y < full_height
assert 0 < width < full_width and x + width <= full_width and y + height <= full_height
before = perf / ('photo-exif-' + label + '-before.jpg')
after = perf / ('photo-exif-' + label + '-after.jpg')

def score(crop):
    filters = '[0:v]' + crop + 'scale=640:480:flags=area,format=gray[a];[1:v]scale=640:480:flags=area,format=gray[b];[a][b]ssim'
    run = subprocess.run([r'C:\ffmpeg\bin\ffmpeg.exe', '-hide_banner', '-noautorotate', '-i', str(before),
                          '-noautorotate', '-i', str(after), '-filter_complex', filters,
                          '-frames:v', '1', '-f', 'null', '-'], capture_output=True, text=True, check=True)
    matches = re.findall(r'All:([0-9.]+)', run.stderr)
    assert len(matches) == 1, run.stderr
    return float(matches[0])

predicted = score(f'crop={width}:{height}:{x}:{y},')
uncropped = score('')
result = {'crops': crops, 'zoom_factor': full_width / width,
          'predicted_ssim': predicted, 'uncropped_ssim': uncropped}
(perf / ('camera-' + label + '-geometry.json')).write_text(json.dumps(result, indent=2))
assert predicted > 0.75 and predicted > uncropped + 0.1, result
print(json.dumps(result), flush=True)
