from pathlib import Path
import json
import re
from statistics import median

root = Path(__file__).resolve().parent


def still_allocations(name):
    width = None
    times = []
    for line in (root / name).read_text().splitlines():
        stream = re.search(r'Stream #0,.*width: (\d+)', line)
        if stream:
            width = int(stream[1])
        stage = re.search(r'start stages us allocation=(\d+)', line)
        if stage and width == 4152:
            times.append(int(stage[1]))
    return times


before = still_allocations('camera-start-stages.log')
after = still_allocations('camera-raw-system-heap.log')
assert len(before) == len(after) == 3, (before, after)
assert median(after) < median(before) / 3, (before, after)
for name, sensor in [('camera-raw-system-heap.log', 'rear-camera@2d'),
                     ('camera-raw-heap-front.log', 'front-camera@10')]:
    text = (root / name).read_text()
    assert sensor in text, name
    assert text.count('Preview session ready after capture in') == 3, name
    assert 'FATAL EXCEPTION' not in text, name

packets = json.loads((root / 'video-raw-system-heap-packets.json').read_text())['packets']
assert len(packets) == 131, len(packets)
for key in ['pts_time', 'dts_time']:
    values = [float(packet[key]) for packet in packets]
    assert all(a < b for a, b in zip(values, values[1:])), key
print('RAW allocation before/after us:', before, after)
print('Rear/front capture readiness and original video PTS/DTS checks passed.')
