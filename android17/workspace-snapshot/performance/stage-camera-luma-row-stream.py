"""Promote the pixel-exact, hardware-checked luma implementation to ROM inputs."""
from pathlib import Path
import hashlib
import json
import shutil

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
root = base / 'lineage'
camera = root / 'device/motorola/msm8916-common/mainline-camera'
product = root / 'out/target/product/osprey/system/vendor'
expected = '51861a7b30bc4ec178ecd602148a8301d2c810fa1c9bbd544b7c5e1157ea9df9'
previous = '62319ec52a608bc537e093a5eb86a6e3f2f367eff5b4fd3907c6c7bfb47be0bd'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

source = base / 'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp'
assert sha(source) == '57b3f18a15c8aca6c60cd17b893c7b1bc370ba9c8f23a5aa9b2e2c95b0c4a4b6'
before = (perf / 'debayer-before-luma-row-stream.cpp').read_text()
after = source.read_text()
# RAW64 generates these sections; parent-only filtering must not change its ABI/code.
for start, end in (
        ('static constexpr int8_t colourMatrix[]', '\nstatic int colourToNv12('),
        ('#define GAMMA(', 'template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer8_')):
    assert before[before.index(start):before.index(end)] == after[after.index(start):after.index(end)]
for pattern in ('BGBG', 'GRGR', 'GBGB', 'RGRG'):
    marker = 'template<bool addAlphaByte, bool ccmEnabled>\nvoid DebayerCpu::debayer10P_' + pattern
    old_start, new_start = before.index(marker), after.index(marker)
    assert before[old_start:before.index('\n}\n', old_start)] == after[new_start:after.index('\n}\n', new_start)]
assert json.loads((perf / 'camera-luma-row-stream-isp-verification.json').read_text())['all_hashes_equal']
video = json.loads((perf / 'camera-luma-row-stream-video-zoom-snapshot.json').read_text())
assert {s['codec_type'] for s in video['streams']} == {'video', 'audio'}
library = perf / 'libcamera-luma-row-stream.so'
assert sha(library) == expected
manifest_path = camera / 'raw64-runtime-manifest.json'
manifest = json.loads(manifest_path.read_text())
assert manifest['files']['lib/libcamera.so'] in (previous, expected)
for relative, digest in manifest['files'].items():
    assert sha(camera / 'prebuilt' / Path(relative).name) == digest
    assert sha(product / relative) == digest
for target in (camera / 'prebuilt/libcamera.so', product / 'lib/libcamera.so'):
    shutil.copy2(library, target)
    assert sha(target) == expected
manifest['files']['lib/libcamera.so'] = expected
manifest_path.write_text(json.dumps(manifest, indent=2) + '\n')
decision_path = perf / 'camera-luma-row-stream-decision.json'
decision = json.loads(decision_path.read_text())
decision.update(decision='accepted for bounded scratch memory and filter CPU reduction',
                whole_capture_speedup_proven=False, libcamera_sha256=expected,
                raw64_generated_sections_unchanged=True, system_image_rebuilt=False)
decision_path.write_text(json.dumps(decision, indent=2) + '\n')
print(json.dumps(decision, indent=2))
