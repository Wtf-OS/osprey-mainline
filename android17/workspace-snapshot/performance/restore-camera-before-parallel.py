from pathlib import Path
import subprocess

perf = Path(__file__).resolve().parent
base = Path('/home/debian/osprey-port')
root = base / 'libcamera-osprey/src/libcamera/software_isp'
for suffix in ['cpp', 'h']:
    p = root / ('debayer_cpu.' + suffix)
    assert 'parallelNv12_' in p.read_text()
    (perf / ('debayer-parallel-rejected.' + suffix)).write_text(p.read_text())
    p.write_text((perf / ('debayer-before-parallel.' + suffix)).read_text())
subprocess.run([str(base / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'), '-C', str(base / 'libcamera-a16-build-arm'), '-j4', 'src/android/libcamera-hal.so'], check=True)
subprocess.run([str(base / 'mesa-tools/bin/meson'), 'install', '-C', str(base / 'libcamera-a16-build-arm'), '--no-rebuild', '--destdir', str(base / 'libcamera-a16-stage')], check=True)
exec((perf / 'stage-camera-parallel-nv12.py').read_text().replace('camera-parallel-nv12-runtime-hashes.json','camera-parallel-restored-runtime-hashes.json'))
