from pathlib import Path
import re, shutil, subprocess
root = Path('/home/debian/osprey-port/lineage')
vendor = root / 'out/target/product/osprey/system/vendor'
stage = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/thermal/stage')
readelf = root / 'prebuilts/clang/host/linux-x86/clang-r596125/bin/llvm-readelf'
queue = [vendor / 'bin/hw/android.hardware.thermal-service.pixel']
for module_path in ['hardware/google/pixel/pixelstats/pixelatoms-cpp', 'hardware/google/interfaces/power/pixel-power-ext-V1-ndk']:
    artifact = root / 'out/soong/.intermediates' / module_path / 'android_vendor_arm_armv8-a_cortex-a53_shared' / (module_path.rsplit('/', 1)[1] + '.so')
    target = stage / 'lib' / artifact.name
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(artifact, target)
seen = set()
while queue:
    source = queue.pop()
    if source in seen:
        continue
    seen.add(source)
    assert source.is_file(), source
    target = stage / source.relative_to(vendor)
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
    dynamic = subprocess.check_output([str(readelf), '-d', str(source)], text=True)
    for name in re.findall(r'Shared library: \[([^]]+)\]', dynamic):
        candidate = vendor / 'lib' / name
        if candidate.is_file():
            queue.append(candidate)
for source, relative in [
    (root / 'device/motorola/msm8916-common/configs/thermal-osprey.json', 'etc/thermal-osprey.json'),
    (root / 'hardware/google/pixel/thermal/android.hardware.thermal-service.pixel.rc', 'etc/init/android.hardware.thermal-service.pixel.rc'),
    (root / 'hardware/google/pixel/thermal/android.hardware.thermal-service.pixel.xml', 'etc/vintf/manifest/android.hardware.thermal-service.pixel.xml'),
]:
    target = stage / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(source, target)
print('\n'.join(str(p.relative_to(stage)) for p in stage.rglob('*') if p.is_file()))