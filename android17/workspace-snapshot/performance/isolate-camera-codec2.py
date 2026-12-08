from pathlib import Path
import shutil, json

w = Path('/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance')
stage = w / 'venus-codec2-stage'
records = json.loads((w / 'camera-codec2-dependencies.json').read_text())
private = stage / 'lib/venus-codec2'
private.mkdir(exist_ok=True)
for record in records:
    if record['path'].startswith('lib/'):
        src = stage / record['path']
        if src.is_file(): shutil.move(src, private / src.name)
        assert (private / src.name).is_file()
rc = stage / 'etc/init/android.hardware.media.c2-service-v4l2.rc'
s = rc.read_text()
if 'setenv LD_LIBRARY_PATH' not in s:
    rc.write_text(s + '    setenv LD_LIBRARY_PATH /vendor/lib/venus-codec2\n')
print('Codec2 runtime libraries isolated from existing graphics/camera/audio HAL libraries.')
