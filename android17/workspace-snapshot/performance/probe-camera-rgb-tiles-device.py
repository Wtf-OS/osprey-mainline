from pathlib import Path
import json
import re
import sys

perf = Path(__file__).resolve().parent
label = sys.argv[1]
assert re.fullmatch(r'[a-z0-9-]+', label)
measurements = []

def snapshot(shell):
    rows = [row.split() for row in shell('cat /proc/vmstat').splitlines()]
    vm = {key: int(value) for key, value in rows
          if key in ('pswpin', 'pswpout', 'pgmajfault') or key.startswith(('allocstall', 'pgscan_direct'))}
    pid = shell('pidof android.hardware.camera.provider@2.4-service').strip()
    assert re.fullmatch(r'[0-9]+', pid), pid
    status = shell('cat /proc/' + pid + '/status')
    return {'vm': vm, 'provider_pid': int(pid),
            'provider_kib': {key: int(value) for key, value in re.findall(r'^(VmHWM|VmRSS):\s+(\d+) kB', status, re.M)}}

def measured_take(take, shell, name):
    before = snapshot(shell)
    photo = take(name)
    after = snapshot(shell)
    assert before['provider_pid'] == after['provider_pid']
    measurements.append({'photo': photo, 'before': before, 'after': after,
                         'delta': {key: value - before['vm'][key] for key, value in after['vm'].items()}})
    return photo

script = (perf / 'probe-camera-worker-colour.py').read_text()
anchor = "photo = probe['take']('worker-' + label + '-' + str(i + 1))"
assert script.count(anchor) == 1
script = script.replace(anchor, "photo = measured_take(probe['take'], shell, 'worker-' + label + '-' + str(i + 1))")
try:
    exec(compile(script, str(perf / 'probe-camera-worker-colour.py'), 'exec'))
finally:
    (perf / ('camera-rgb-tiles-' + label + '-memory.json')).write_text(json.dumps(measurements, indent=2))
