"""Stage the calibrated AF timing and empty-camera enumeration recovery."""
from pathlib import Path
import hashlib
import json
import re
import shutil

perf = Path(__file__).resolve().parent
port = Path('/home/debian/osprey-port')
root = port / 'lineage'
camera = root / 'device/motorola/msm8916-common/mainline-camera'
product = root / 'out/target/product/osprey'
sources = {
    port/'libcamera-osprey/src/libcamera/pipeline/simple/simple.cpp': 'ad02452c03d18c067996150780a2e87f254b3e0b30d8d30a1fae18e1ca0ce077',
    port/'libcamera-osprey/src/libcamera/software_isp/debayer_cpu.cpp': '57b3f18a15c8aca6c60cd17b893c7b1bc370ba9c8f23a5aa9b2e2c95b0c4a4b6',
    root/'packages/apps/Camera2/src/com/android/camera/app/CameraController.java': '0fe58c55fe16bff44cbf59ca02ea2a6b32f9d0e86bf772c1e2f2929b0542a644',
    root/'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java': 'ea148ee31d7cada46b81aa92fbc0544725235e45384d47f6a8e185e596c0f57e',
}

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

for path, digest in sources.items():
    assert sha(path) == digest, path
comparison = json.loads((perf/'camera-af-settle-cal-comparison.json').read_text())['summary']
assert comparison['photo_count'] == 8
assert comparison['trial_sweep_median_seconds'] < comparison['reference_sweep_median_seconds'] * 0.9
assert comparison['trial_detail_median'] > comparison['reference_detail_median'] * 0.9
distance_log = (perf/'camera-af-shorter-distance-ready.log').read_text(errors='replace')
positions = list(map(int, re.findall(r'Osprey focus selected (\d+) settled contrast', distance_log)))
assert len(set(positions)) >= 2, positions
assert 'FATAL EXCEPTION' not in distance_log and 'Fatal signal' not in distance_log
final_photo = json.loads((perf/'camera-af-shorter-final-photo.json').read_text())
assert final_photo['size'] == [4152,3120]
video = json.loads((perf/'camera-af-startup-video-zoom-snapshot.json').read_text())
assert {stream['codec_type'] for stream in video['streams']} == {'video','audio'}
assert video['photo_size'] == [1280,720] and video['crops']['normal'] != video['crops']['zoomed']
core = perf/'libcamera-af-shorter-settle.so'
core_hash = 'de12ccc4045b58cb020e6e0b018bf996e8c733eb570644b240b30e1916727b31'
apk = perf/'Camera2-scoped.apk'
apk_hash = '5dac104f3a74f9967bb3fdc70295800b7a0c72fa29db3d709b83dac6e06d8425'
assert sha(core) == core_hash and sha(apk) == apk_hash
assert core.read_bytes()[:5] == b'\x7fELF\x01'
stage = port/'camera-af-shorter-settle-stage/vendor/lib'
for name, digest in (
        ('libcamera-hal.so','3849d15ed14f11bef781e32000d11906e9693f0b24969a9456e84c5537a9065d'),
        ('libcamera-base.so','61fd06ad2b08cc85baf6ce61b6b59131d79a7f437c82dfcd46b75135a89fd709')):
    assert sha(stage/name) == sha(camera/'prebuilt'/Path(name).name) == digest
manifest_path = camera/'raw64-runtime-manifest.json'
manifest = json.loads(manifest_path.read_text())
assert manifest['files']['lib/libcamera.so'] in (
    '51861a7b30bc4ec178ecd602148a8301d2c810fa1c9bbd544b7c5e1157ea9df9', core_hash)
for relative, digest in manifest['files'].items():
    assert sha(camera/'prebuilt'/Path(relative).name) == sha(product/'system/vendor'/relative) == digest
apk_target = product/'system/product/app/Camera2/Camera2.apk'
assert sha(apk_target) in ('629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2',apk_hash)
for target in (camera/'prebuilt/libcamera.so',product/'system/vendor/lib/libcamera.so'):
    shutil.copy2(core,target)
    assert sha(target) == core_hash
shutil.copy2(apk,apk_target)
assert sha(apk_target) == apk_hash
manifest['files']['lib/libcamera.so'] = core_hash
manifest_path.write_text(json.dumps(manifest,indent=2)+'\n')
result = {'libcamera_sha256':core_hash,'apk_sha256':apk_hash,
          'af_comparison':comparison,'moving_scene_selected_positions':positions,
          'user_confirmed_near_far_focus':True,'final_photo':final_photo,
          'video_zoom_snapshot_stop_and_full_decode_checked':True,
          'system_image_rebuilt':False,'whole_capture_speedup_proven':False}
(perf/'camera-af-startup-product-verification.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
