"""Record the existing movie probe with a quiet eight-second provider counter window."""
from pathlib import Path
import json
import re
import subprocess
import sys
import time

perf = Path(__file__).resolve().parent
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
label = sys.argv[1]
assert re.fullmatch(r'[a-z0-9-]+', label)
output = perf/('camera-' + label + '-counters.json')
assert not output.exists()

def parse(text):
    start = text.rfind(') ')
    assert start > 0
    fields = text[start + 2:].split()
    assert len(fields) >= 13
    return {'minflt': int(fields[7]), 'majflt': int(fields[9]),
            'utime': int(fields[11]), 'stime': int(fields[12])}

fixture = ['R'] + ['0'] * 20
for index, value in [(7, 11), (9, 2), (11, 13), (12, 17)]:
    fixture[index] = str(value)
assert parse('123 (name) with spaces) ' + ' '.join(fixture)) == {'minflt': 11, 'majflt': 2, 'utime': 13, 'stime': 17}

def shell(command):
    return subprocess.check_output([adb, '-s', 'ZY2223C9DZ', 'shell', command], timeout=30).decode()

def sample():
    pid = shell('pidof android.hardware.camera.provider@2.4-service').strip()
    assert pid.isdigit()
    return {'pid': int(pid), **parse(shell('cat /proc/' + pid + '/stat')), 'clock': time.monotonic()}

ticks = int(shell('getconf CLK_TCK').strip())
assert ticks > 0
script = (perf/'probe-camera-parallel-video.py').read_text().replace('logcat -c; ', '').replace('parallel-nv12', label)
assert script.count('time.sleep(15)') == 1
script = script.replace('time.sleep(15)', '''time.sleep(3)
counter_before = sample()
time.sleep(8)
counter_after = sample()
assert counter_before['pid'] == counter_after['pid']
elapsed = counter_after['clock'] - counter_before['clock']
delta = {k: counter_after[k] - counter_before[k] for k in ['minflt','majflt','utime','stime']}
assert elapsed > 0 and all(v >= 0 for v in delta.values())
counter_output.write_text(json.dumps({'before':counter_before,'after':counter_after,'delta':delta,
 'seconds':elapsed,'minflt_per_second':delta['minflt']/elapsed,
 'cpu_seconds_per_second':(delta['utime']+delta['stime'])/ticks/elapsed},indent=2))
time.sleep(4)''')
scope = {'__file__': str(perf/'probe-camera-parallel-video.py'), '__name__': '__main__',
         'sample': sample, 'counter_output': output, 'ticks': ticks}
try:
    exec(compile(script, str(perf/'probe-camera-parallel-video.py'), 'exec'), scope)
except BaseException:
    shell('input keyevent KEYCODE_BACK')
    raise
print(output.read_text())
