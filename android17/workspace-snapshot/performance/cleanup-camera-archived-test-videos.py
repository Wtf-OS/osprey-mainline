from pathlib import Path
import hashlib
import json
import re
import subprocess

perf = Path(__file__).resolve().parent
adb = r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe'
archives = {}
for pattern in ['video-*.mp4', 'venus-camera2*.mp4']:
    for p in perf.glob(pattern):
        archives[hashlib.sha256(p.read_bytes()).hexdigest()] = p.name
files = subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','ls /sdcard/Movies/VID_*.mp4'],timeout=30).decode().splitlines()
assert files and all(re.fullmatch(r'/sdcard/Movies/VID_\d{8}_\d{6}\.mp4',p) for p in files)
hashes = subprocess.check_output([adb,'-s','ZY2223C9DZ','shell','sha256sum '+' '.join(files)],timeout=120).decode().splitlines()
assert len(hashes)==len(files)
assets = {}
for line in hashes:
    digest,path = line.split()
    assert path in files
    if digest in archives:
        assets[Path(path).name] = archives[digest]
assert assets
(perf/'camera-archived-test-cleanup-plan.json').write_text(json.dumps(assets,indent=2))
source = (perf/'cleanup-camera-own-test-videos.py').read_text()
a = source.index('assets={')
b = source.index('\ndef shell',a)
source = source[:a] + 'assets='+repr(assets) + source[b:]
source = source.replace('camera-test-videos-removed.json','camera-more-test-videos-removed.json')
exec(compile(source,str(perf/'cleanup-camera-own-test-videos.py'),'exec'))
