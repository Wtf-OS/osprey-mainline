"""Break down touch -> first changed scrcpy frame latency.

Usage: python analyze-touch.py LABEL

Reads LABEL.json / LABEL.h264 (and LABEL-trace.txt when present) from measure-touch.py.
All device times come from one ftrace clock; host times are mapped onto it with the
smallest (device receive - host send) delta of the injected touch events.
"""
import bisect
import json
from pathlib import Path
import re
import statistics
import subprocess
import sys

folder = Path(__file__).parent
SCALE = 4
LINE = re.compile(r'\(\s*(\d+|-+)\)\s+\[\d+\]\s+\S+\s+([\d.]+): tracing_mark_write: ([BEC])\|(\d+)\|?(.*)')


def decode(path, width, height):
    w, h = width // SCALE, height // SCALE
    raw = subprocess.run(['ffmpeg', '-v', 'error', '-f', 'h264', '-i', str(path), '-vf',
                          f'scale={w}:{h},format=gray', '-f', 'rawvideo', '-'],
                         capture_output=True, check=True).stdout
    return w, h, [raw[i:i + w * h] for i in range(0, len(raw) - w * h + 1, w * h)]


def changed(a, b, w, box, level=24):
    x0, y0, x1, y1 = box
    count = 0
    for y in range(y0, y1):
        row = y * w
        for x in range(x0, x1):
            if abs(a[row + x] - b[row + x]) > level:
                count += 1
    return count


def parse_trace(path):
    data = {'inject': [], 'dispatch': [], 'convert': [], 'encode': [], 'done': {},
            'composite': [], 'release': []}
    stacks = {}
    for line in path.open(errors='replace'):
        if 'tracing_mark_write' not in line:
            continue
        m = LINE.search(line)
        if not m:
            continue
        ts, kind, pid, name = float(m.group(2)), m.group(3), m.group(4), m.group(5)
        tid = line[:24].strip().rsplit('-', 1)[-1]
        stack = stacks.setdefault(tid, [])
        if kind == 'B':
            stack.append((name, ts))
            if name == 'interceptMotionBeforeQueueing':
                data['inject'].append(ts)
            elif name.startswith('composite '):
                data['composite'].append(ts)
            elif name.startswith('CCodecBufferChannel::onWorkDone(c2.v4l2.avc.encoder'):
                stamp = int(name.rsplit('@ts=', 1)[1].rstrip(')')) / 1e6
                data['done'].setdefault(round(stamp, 6), ts)
        elif kind == 'E' and stack:
            name, begin = stack.pop()
            if name == 'convertBlock':
                data['convert'].append((begin, ts))
            elif name == 'encode':
                data['encode'].append((begin, ts))
            elif name.startswith('publishMotionEvent') and 'action=DOWN' in name:
                data['dispatch'].append(begin)
    return data


def main(label):
    meta = json.loads((folder / f'{label}.json').read_text())
    mode, width, height = meta['mode'], meta['width'], meta['height']
    frames = [f for f in meta['frames'] if f['pts'] > 0]
    w, h, images = decode(folder / f'{label}.h264', width, height)
    if len(images) != len(frames):
        print('warning: decoded', len(images), 'frames for', len(frames), 'packets')
    count = min(len(images), len(frames))
    frames, images = frames[:count], images[:count]

    trace_path = folder / f'{label}-trace.txt'
    trace = parse_trace(trace_path) if trace_path.exists() else None

    sends = []
    for touch in meta['touches']:
        sends.append(touch['down'])
        sends.extend(touch.get('moves', []))
        sends.append(touch['up'])
    offset = None
    if trace and trace['inject']:
        # A wrapped ring buffer keeps only the newest events, so align from the end.
        kept = min(len(sends), len(trace['inject']))
        injects = trace['inject'][-kept:]
        device_of = dict(zip(sends[-kept:], injects))
        deltas = [d - s for d, s in zip(injects, sends[-kept:])]
        offset = min(deltas)
        print(f'clock: inject delta spread {1000 * (max(deltas) - offset):.1f} ms '
              f'over {len(deltas)} of {len(sends)} events')

    rows = []
    for touch in meta['touches']:
        down = touch['down']
        if mode == 'spot':
            cx, cy = touch['x'] // SCALE, touch['y'] // SCALE
            box = (cx - 12, cy - 12, cx + 12, cy + 12)
            minimum = 15
        else:
            box = (0, 60 // SCALE, w, h // 2)
            minimum = 150
        device_down = device_of.get(down) if offset is not None else None
        # Baseline: last frame captured before the touch reached the device.
        reference = None
        for i, frame in enumerate(frames):
            before = (frame['pts'] < device_down) if device_down else (frame['host'] < down)
            if before:
                reference = i
        if reference is None:
            continue
        hit = None
        for i in range(reference + 1, len(frames)):
            if changed(images[reference], images[i], w, box) >= minimum:
                hit = i
                break
        if hit is None:
            print('no change found for touch at', round(down, 3))
            continue
        frame = frames[hit]
        row = {'host_total': frame['host'] - down, 'frames_after': hit - reference}
        if device_down is not None:
            row['device_down'] = device_down
            pts = frame['pts']
            row['input_to_pts'] = pts - device_down
            dispatch = next((t for t in trace['dispatch'] if t >= device_down), None)
            if dispatch is not None:
                row['inject_to_dispatch'] = dispatch - device_down
            comp = trace['composite']
            k = bisect.bisect_right(comp, pts + 0.0005) - 1
            if k >= 0:
                row['composite_to_pts'] = pts - comp[k]
            convert = next((c for c in trace['convert'] if c[0] >= pts), None)
            encode = next((e for e in trace['encode'] if e[0] >= pts), None)
            done = trace['done'].get(round(pts, 6))
            if convert:
                row['pts_to_convert'] = convert[0] - pts
                row['convert'] = convert[1] - convert[0]
            if encode and convert:
                row['convert_to_encode_end'] = encode[1] - convert[1]
            if done and encode:
                row['venus'] = done - encode[1]
            if done:
                row['pts_to_output'] = done - pts
                row['output_to_host'] = frame['host'] + offset - done
        rows.append(row)

    keys = ['host_total', 'inject_to_dispatch', 'input_to_pts', 'composite_to_pts',
            'pts_to_convert', 'convert', 'convert_to_encode_end', 'venus', 'pts_to_output',
            'output_to_host', 'frames_after']
    print(f'{label} ({mode}), {len(rows)} gestures; median [min..max] ms')
    for key in keys:
        values = [r[key] for r in rows if key in r]
        if not values:
            continue
        if key == 'frames_after':
            print(f'  {key:22s} {statistics.median(values):6.1f}  [{min(values)}..{max(values)}]')
        else:
            print(f'  {key:22s} {1000 * statistics.median(values):6.1f}  '
                  f'[{1000 * min(values):.1f}..{1000 * max(values):.1f}]')
    (folder / f'{label}-analysis.json').write_text(json.dumps(rows, indent=1))


main(sys.argv[1])
