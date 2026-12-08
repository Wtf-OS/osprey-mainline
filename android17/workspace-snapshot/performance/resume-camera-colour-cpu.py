"""Build and measure the pending camera colour conversion on the test osprey."""
from pathlib import Path
import json
import re
import subprocess
import sys

perf = Path(__file__).resolve().parent
linux_perf = '/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance'
base = '/home/debian/osprey-port'
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
device = [adb, '-s', 'ZY2223C9DZ']


def run(*args):
    subprocess.run(list(args), check=True)


def shell(command):
    return subprocess.check_output([*device, 'shell', command], text=True, timeout=30)


def wsl(*args):
    run('wsl', '-d', 'Debian', '--', *args)


def benchmark(path):
    matches = re.findall(
        r'processed 120 frames in (\d+)us, (\d+) us/frame, cpu (\d+) us/frame \((\d+) samples\)',
        path.read_text(errors='replace'))
    assert len(matches) == 1, (path, matches)
    total, wall, cpu, samples = map(int, matches[0])
    assert total > 0 and samples == 120 and 0 < cpu <= wall * 1.01
    return {'wall_us_per_frame': wall, 'main_thread_cpu_us_per_frame': cpu,
            'cpu_samples': samples}


assert shell('getprop ro.product.device').strip() == 'osprey'
assert shell('getprop ro.build.version.sdk').strip() == '37'
assert shell('getenforce').strip() == 'Enforcing'
assert shell('getprop init.svc.vendor.camera-provider-2-4').strip() == 'running'

wsl('python3', linux_perf + '/apply-camera-colour-nv12-fused.py')
wsl('python3', linux_perf + '/build-check-camera-colour-nv12-fused.py', '--production')
run(*device, 'push', str(perf / 'check-camera-colour-nv12-fused'),
    '/data/local/tmp/check-camera-colour-nv12-fused')
print(shell('chmod 0755 /data/local/tmp/check-camera-colour-nv12-fused; '
            'LD_LIBRARY_PATH=/vendor/lib /data/local/tmp/check-camera-colour-nv12-fused'))
wsl(base + '/lineage/prebuilts/build-tools/linux-x86/bin/ninja',
    '-C', base + '/libcamera-a16-build-arm', '-j4',
    'src/android/libcamera-hal.so', 'src/ipa/softisp/ipa_softisp.so')
wsl(base + '/mesa-tools/bin/meson', 'install', '-C', base + '/libcamera-a16-build-arm',
    '--no-rebuild', '--destdir', base + '/libcamera-a16-stage')
wsl('python3', linux_perf + '/stage-camera-parallel-nv12.py',
    'camera-colour-cpu-fused-hashes.json')
run(*device, 'push', str(perf / 'camera-runtime-preview'), '/data/local/tmp/')
run(*device, 'shell', 'sh', '/data/local/tmp/install-camera-preview-runtime.sh')
run(sys.executable, str(perf / 'verify-camera-fps-runtime.py'),
    'camera-colour-cpu-fused-hashes.json')

probe = perf / 'probe-camera-parallel-video.py'
code = probe.read_text().replace('video-parallel-nv12', 'video-colour-cpu-fused')
code = code.replace('camera-parallel-nv12', 'camera-colour-cpu-fused')
code = code.replace('logcat -c; ', '').replace('time.sleep(15)', 'time.sleep(25)')
log_path = perf / 'camera-colour-cpu-fused-video-live.log'
with log_path.open('wb') as output:
    logger = subprocess.Popen([*device, 'logcat', '-v', 'threadtime', '-T', '1'],
                              stdout=output, stderr=subprocess.STDOUT)
    try:
        exec(compile(code, str(probe), 'exec'), {'__file__': str(probe)})
    finally:
        logger.terminate()
        logger.wait(timeout=10)

comparison = {
    'control': benchmark(perf / 'camera-colour-cpu-control-video-live.log'),
    'candidate': benchmark(log_path),
}
(perf / 'camera-colour-cpu-comparison.json').write_text(json.dumps(comparison, indent=2))
print(json.dumps(comparison, indent=2))
print('Comparison complete. Keep the logs for review; the profiling configuration is still active.')
