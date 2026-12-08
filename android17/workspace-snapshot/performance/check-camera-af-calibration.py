from pathlib import Path
import json
import re

root = Path(__file__).resolve().parent
results = {}
for variant in ['before', 'after', 'confirm', '100', '120', 'coarse', 'bracket', 'restored']:
    scans = []
    for line in (root / f'camera-af-settle-{variant}.log').read_text().splitlines():
        match = re.match(r'\d+-\d+ (\d+):(\d+):(\d+\.\d+)', line)
        if not match:
            continue
        time = int(match[1]) * 3600 + int(match[2]) * 60 + float(match[3])
        if 'AF status is state:ACTIVE_SCAN' in line:
            scans.append({'start': time, 'samples': []})
        sample = re.search(r'Osprey focus position (\d+) contrast ([0-9.e+-]+)', line)
        if sample and scans:
            scans[-1]['samples'].append([int(sample[1]), float(sample[2])])
        selected = re.search(r'Osprey focus selected (\d+)', line)
        if selected and scans:
            scans[-1]['duration_seconds'] = round(time - scans[-1]['start'], 3)
            scans[-1]['selected'] = int(selected[1])
    assert len(scans) == (1 if variant == 'restored' else 2), (variant, scans)
    assert all('selected' in scan and len(scan['samples']) >= 16 for scan in scans), variant
    results[variant] = scans
    print(variant, [(scan['duration_seconds'], scan['selected']) for scan in scans])

baseline = {scan['selected'] for variant in ['before', 'confirm', 'restored']
            for scan in results[variant]}
assert baseline == {336}, baseline
for variant in ['after', '100', '120', 'coarse', 'bracket']:
    assert {scan['selected'] for scan in results[variant]} == {352}, variant
(root / 'camera-af-calibration-results.json').write_text(json.dumps(results, indent=2) + '\n')
print('Short waits shifted the measured peak; validated 150 ms was restored.')
