from pathlib import Path
import json
import re
import runpy
import time
import xml.etree.ElementTree as ET

perf = Path(__file__).resolve().parent
h = runpy.run_path(str(perf / 'probe-camera-exif-flash.py'), run_name='probe')
shell = h['shell']

def switch():
    h['panel']()
    ui = ET.fromstring(shell('cat /data/local/tmp/camera-exif-ui.xml'))
    nodes = [n for n in ui.iter('node') if n.attrib.get('resource-id') ==
             'com.android.camera2:id/camera_toggle_button' and n.attrib.get('enabled') == 'true']
    assert len(nodes) == 1
    x1, y1, x2, y2 = map(int, re.findall(r'\d+', nodes[0].attrib['bounds']))
    shell(f'input tap {(x1+x2)//2} {(y1+y2)//2}')

def ready(camera):
    for attempt in range(30):
        time.sleep(1)
        dump = shell('dumpsys media.camera')
        if (f'(Camera ID: {camera},' in dump and 'Device status: ACTIVE' in dump
                and any(int(n) > 0 for n in re.findall(r'Frames produced: (\d+)', dump))):
            return
    raise AssertionError('Camera not active: ' + str(camera))

shell('am force-stop com.android.camera2; am start -a android.media.action.STILL_IMAGE_CAMERA -n com.android.camera2/com.android.camera.CameraActivity')
ready(0)
switched = False
try:
    switch()
    switched = True
    ready(1)
    shell('sh /data/local/tmp/probe-camera-pinch-inward.sh')
    time.sleep(2)
    normal = shell('dumpsys media.camera')
    first = h['take']('reader-close-front-normal')
    shell('sh /data/local/tmp/probe-camera-pinch.sh')
    time.sleep(2)
    zoomed = shell('dumpsys media.camera')
    second = h['take']('reader-close-front-zoomed')
    front = normal.split('== Camera HAL device device@3.3/legacy/1 (v3.3) static information: ==', 1)[1]
    configs = front.split('android.scaler.availableStreamConfigurations', 1)[1].split('android.scaler.', 1)[0]
    jpeg_sizes = [tuple(map(int, size)) for size in re.findall(r'\[33 (\d+) (\d+) OUTPUT\s*\]', configs)]
    maximum = max(jpeg_sizes, key=lambda size: size[0] * size[1])
    assert maximum == (2552, 1920), jpeg_sizes
    assert first['size'] == second['size'] == maximum, (first, second, maximum)
    pattern = r'android\.scaler\.cropRegion[^\n]*\n\s*\[([^]]+)\]'
    crops = {label: [tuple(map(int, value.split())) for value in re.findall(pattern, dump)]
             for label, dump in (('normal', normal), ('zoomed', zoomed))}
    assert any(len(a) == len(b) == 4 and 0 < b[2]*b[3] < a[2]*a[3]
               for a,b in zip(crops['normal'], crops['zoomed'])), crops
    (perf / 'camera-reader-close-front.json').write_text(json.dumps(
        {'normal': first, 'zoomed': second, 'crops': crops}, indent=2))
finally:
    if switched:
        switch()
        ready(0)
        shell('sh /data/local/tmp/probe-camera-pinch-inward.sh')
