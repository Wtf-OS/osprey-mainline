from pathlib import Path
import hashlib
import json
import shutil
import sys

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
exec((perf / 'stage-camera-runtime.py').read_text())
stage = base / 'libcamera-a16-stage/vendor'
product = base / 'lineage/out/target/product/osprey/system/vendor'
hashes = {}
for rel in ['lib/libcamera.so', 'lib/libcamera-base.so', 'lib/libcamera-hal.so', 'lib/libcamera/ipa/ipa_softisp.so', 'lib/libcamera/ipa/ipa_softisp.so.sign', 'bin/libcamera/softisp_ipa_proxy']:
    dest = product / ('lib/hw/libcamera-hal.so' if rel == 'lib/libcamera-hal.so' else rel)
    shutil.copy2(stage / rel, dest)
    hashes[rel] = hashlib.sha256((stage / rel).read_bytes()).hexdigest()
(perf / (sys.argv[1] if len(sys.argv) > 1 else 'camera-parallel-nv12-runtime-hashes.json')).write_text(json.dumps(hashes, indent=2))
