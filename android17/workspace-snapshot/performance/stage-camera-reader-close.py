from pathlib import Path
import hashlib
import json
import shutil
import zipfile

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/lineage')
product = root / 'out/target/product/osprey'
source = root / 'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

assert sha(source) == 'ea148ee31d7cada46b81aa92fbc0544725235e45384d47f6a8e185e596c0f57e'
apk = perf / 'Camera2-scoped.apk'
expected = '629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2'
assert sha(apk) == expected
with zipfile.ZipFile(apk) as archive:
    dex = archive.read('classes.dex')
    assert len(dex) > 1_000_000 and b'JPEG transfer map-ms=' not in dex
series = json.loads((perf / 'camera-reader-close-memory-series.json').read_text())
assert len(series) == 5 and len({row['pid'] for row in series}) == 1
assert all(row['photo']['size'] == [4152, 3120] for row in series)
video = json.loads((perf / 'camera-reader-close-video-zoom-snapshot.json').read_text())
assert {s['codec_type'] for s in video['streams']} == {'video', 'audio'}
front = json.loads((perf / 'camera-reader-close-front.json').read_text())
assert front['normal']['size'] == front['zoomed']['size'] == [2552, 1920]
assert front['crops']['normal'] != front['crops']['zoomed']
target = product / 'system/product/app/Camera2/Camera2.apk'
assert sha(target) in ('21748c51ad8203f2ad8e2ad0a25175a3028e3faeb9c037ef85175d0ecba1c35e', expected)
shutil.copy2(apk, target)
assert sha(target) == expected
result = {'apk_sha256': expected, 'onecamera_source_sha256': sha(source),
          'libcamera_sha256': sha(product / 'system/vendor/lib/libcamera.so'),
          'repeated_capture_close_cycles': 5, 'same_app_process': True,
          'front_camera_maximum_and_zoom_checked': True,
          'system_image_rebuilt': False, 'whole_capture_speedup_proven': False}
(perf / 'camera-reader-close-product-verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(json.dumps(result, indent=2))
