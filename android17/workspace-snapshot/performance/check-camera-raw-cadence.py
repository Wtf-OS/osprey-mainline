"""Check captured RAW timing evidence, without claiming total camera readiness."""
import json
import re
from pathlib import Path

root = Path(__file__).resolve().parent
results = {}
for name in ['requeue', 'three-buffers']:
    groups = {}
    queues = []
    ready = []
    for line in (root / f'camera-raw-{name}.log').read_text().splitlines():
        frame = re.search(r'Still settle raw sequence=(\d+) age-us=(\d+) sensor-time=(\d+) gate=(\d+)', line)
        queue = re.search(r'Still raw requeue sequence=\d+ us=(\d+)', line)
        finish = re.search(r'Preview session ready after capture in (\d+) ms', line)
        if frame:
            groups.setdefault(frame[4], []).append(int(frame[3]))
        if queue:
            queues.append(int(queue[1]))
        if finish:
            ready.append(int(finish[1]))
    gaps = [(b - a) / 1e6 for frames in groups.values() for a, b in zip(frames, frames[1:])]
    assert groups and gaps and queues and ready
    assert all(gap > 0 for gap in gaps)
    results[name] = {'raw_gaps_ms': gaps, 'requeue_us': queues,
                     'recorded_readiness_ms': ready}
assert max(results['requeue']['raw_gaps_ms']) > 800
assert max(results['three-buffers']['raw_gaps_ms']) < 100
assert max(results['requeue']['requeue_us']) < 100000
# Ring-buffer logs may omit the first shot; recorded values are not a complete benchmark.
(root / 'camera-raw-cadence-results.json').write_text(json.dumps(results, indent=2))
for name, result in results.items():
    print(name, 'max RAW gap ms:', max(result['raw_gaps_ms']),
          'readiness ms:', result['recorded_readiness_ms'])
