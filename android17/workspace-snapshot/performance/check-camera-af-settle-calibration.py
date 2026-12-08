from pathlib import Path
import json
import re
import statistics

perf = Path(__file__).resolve().parent
results = {}
for label in ('base', 'trial', 'confirm'):
    photos = json.loads((perf / f'camera-af-settle-cal-{label}.json').read_text())
    scans = []
    current = None
    for line in (perf / f'camera-af-settle-cal-{label}.log').read_text(errors='replace').splitlines():
        stamp = re.match(r'\d\d-\d\d (\d\d):(\d\d):(\d\d)\.(\d+)', line)
        if not stamp:
            continue
        seconds = int(stamp[1])*3600 + int(stamp[2])*60 + int(stamp[3]) + int(stamp[4])/1000
        if f'I AFSettleCal: OPEN-{label}-' in line:
            current = {'open': seconds, 'samples': []}
        if current is None:
            continue
        sample = re.search(r'Osprey focus position (\d+) contrast ([\d.e+-]+)', line)
        if sample:
            current['samples'].append((seconds, int(sample[1]), float(sample[2])))
        if 'Osprey focus selected ' in line:
            assert len(current['samples']) >= 10, current
            current['sweep_seconds'] = seconds - current['samples'][0][0]
            current['open_to_focus_seconds'] = seconds - current['open']
            scans.append(current)
            current = None
    assert len(scans) == len(photos) == (2 if label == 'confirm' else 3)
    results[label] = {'scans': scans, 'photos': photos}

reference = results['base']['photos'] + results['confirm']['photos']
trial = results['trial']['photos']
ref_scores = [row['quality']['detail'] for row in reference]
trial_scores = [row['quality']['detail'] for row in trial]
ref_times = [s['sweep_seconds'] for label in ('base','confirm') for s in results[label]['scans']]
trial_times = [s['sweep_seconds'] for s in results['trial']['scans']]
assert statistics.median(trial_times) < statistics.median(ref_times) * 0.9
assert min(trial_scores) > max(ref_scores) * 0.9
assert all(row['photo']['size'] == [4152,3120] for row in reference + trial)
assert all(0.8 < row['focus']['settled_contrast']/row['focus']['scan_contrast'] < 1.2 for row in reference+trial)
assert max(abs(a['focus']['position']-b['focus']['position']) for a in reference for b in trial) <= 16
summary = {'reference_sweep_median_seconds': statistics.median(ref_times),
           'trial_sweep_median_seconds': statistics.median(trial_times),
           'reference_detail_median': statistics.median(ref_scores),
           'trial_detail_median': statistics.median(trial_scores),
           'photo_count': len(reference)+len(trial),
           'scope': 'stationary-scene quantitative comparison; moving-distance validation recorded separately'}
(perf / 'camera-af-settle-cal-comparison.json').write_text(json.dumps({'summary':summary,'results':results},indent=2))
print(json.dumps(summary,indent=2))
