"""Compare completed hardware AF scans; require measured settled sharpness."""
import json
import re
import statistics
from pathlib import Path

root = Path(__file__).resolve().parent
results = {}
for variant in ['baseline', 'fast', 'confirm', 'small']:
    scans = []
    samples = []
    for line in (root / f'camera-af-text-{variant}.log').read_text().splitlines():
        time = re.search(r'\d\d-\d\d (\d+):(\d+):(\d+\.\d+)', line)
        sample = re.search(r'Osprey focus position (\d+) contrast ([\d.e+-]+)', line)
        selected = re.search(r'Osprey focus selected (\d+) settled contrast ([\d.e+-]+) scan contrast ([\d.e+-]+)', line)
        if sample:
            assert time
            seconds = int(time[1]) * 3600 + int(time[2]) * 60 + float(time[3])
            samples.append((seconds, int(sample[1]), float(sample[2])))
        if selected:
            if not samples:
                continue  # Log clearing can omit an already running startup scan.
            assert time and len(samples) >= 10
            seconds = int(time[1]) * 3600 + int(time[2]) * 60 + float(time[3])
            scans.append({'seconds': seconds - samples[0][0],
                          'position': int(selected[1]),
                          'settled_contrast': float(selected[2]),
                          'scan_contrast': float(selected[3]),
                          'samples': samples})
            samples = []
    assert len(scans) == 2, (variant, len(scans))
    assert not samples
    assert all(scan['settled_contrast'] > 0 for scan in scans)
    results[variant] = scans
reference = results['confirm']
candidate = results['small']
assert len({s['position'] for s in reference + candidate}) == 1
assert statistics.median(s['seconds'] for s in candidate) < statistics.median(s['seconds'] for s in reference) * 0.9
assert min(s['settled_contrast'] for s in candidate) > max(s['settled_contrast'] for s in reference) * 0.9
# These comparisons establish this stationary scene only, not all focus distances.
(root / 'camera-af-text-results.json').write_text(json.dumps(results, indent=2))
for variant, scans in results.items():
    print(variant, [(round(s['seconds'], 3), s['position'], s['settled_contrast']) for s in scans])
