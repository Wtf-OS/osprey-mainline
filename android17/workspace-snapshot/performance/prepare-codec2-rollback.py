from pathlib import Path
import json, hashlib, shutil
import xml.etree.ElementTree as ET

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
stage = w / 'venus-codec2-stage'
module = stage / 'lib/modules/venus-enc.ko'
module.parent.mkdir(exist_ok=True)
shutil.copy2(w / 'venus-enc-hfi1.ko', module)
assert b'vermagic=7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty ' in module.read_bytes()
for p in (stage / 'etc').rglob('*.xml'): ET.parse(p)
files = sorted(p for p in stage.rglob('*') if p.is_file())
entries = []
for p in files:
    rel = p.relative_to(stage).as_posix()
    assert not any(c in rel for c in [' ', '\n', '..'])
    entries.append({'target': '/vendor/' + rel, 'sha256': hashlib.sha256(p.read_bytes()).hexdigest(), 'bytes': p.stat().st_size})
entries.append({'target': '/vendor/etc/selinux/vendor_file_contexts', 'change': 'Append only the standard mediacodec_exec label for the new executable'})
(w / 'camera-codec2-install-manifest.json').write_text(json.dumps(entries, indent=2) + '\n')
(w / 'camera-codec2-paths.txt').write_text('\n'.join(e['target'] for e in entries) + '\n')
print('Reviewable install scope:', len(entries), 'paths;', sum(e.get('bytes', 0) for e in entries), 'bytes')
