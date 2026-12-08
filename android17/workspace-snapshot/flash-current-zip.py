"""Flash the verified package from TWRP when internal storage cannot hold it."""
from pathlib import Path
from datetime import datetime
import hashlib
import json
import subprocess
import zipfile

base = Path(__file__).resolve().parent
adb = Path(r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe')
device = [str(adb), '-s', 'ZY2223C9DZ']
manifest = json.loads((base/'package/manifest.json').read_text())
package = manifest['packages'][0]
zip_path = base/'package'/package['file']
work = base/'flash-records'/datetime.now().strftime('%Y%m%d-%H%M%S')
work.mkdir(parents=True, exist_ok=False)

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()

def shell(command, timeout=180):
    return subprocess.check_output(device+['shell', command], timeout=timeout, text=True).strip()

assert sha(zip_path) == package['sha256']
assert shell('getprop ro.product.device') == 'osprey'
assert shell('getprop ro.twrp.version').startswith('3.7.')
assert shell('cat /sys/class/block/mmcblk0p31/size') == '32768'
assert shell('cat /sys/class/block/mmcblk0p41/size') == '4751360'
mounts = shell('cat /proc/mounts')
assert not any(line.split()[1] in ('/system', '/system_root') or
               'mmcblk0p41 ' in line for line in mounts.splitlines())

with zipfile.ZipFile(zip_path) as archive:
    parts = sorted(n for n in archive.namelist() if n.startswith('system.'))
    assert parts == [f'system.{i:03d}.img' for i in range(145)]
    total, checksum = 0, hashlib.sha256()
    system = work/'new-system.img'
    with system.open('wb') as output:
        for name in parts:
            with archive.open(name) as stream:
                while chunk := stream.read(1024*1024):
                    total += len(chunk)
                    checksum.update(chunk)
                    output.write(chunk)
    assert total == 2432696320 and checksum.hexdigest() == manifest['system_sha256']
    boot = work/'new-boot.img'
    boot.write_bytes(archive.read('boot.img'))
    assert boot.stat().st_size == 16777216 and sha(boot) == manifest['boot_sha256']

    print('Writing system from verified ZIP', flush=True)
    # ADB sync confirms the complete transfer; exec-in can finish before remote dd.
    subprocess.run(device+['push', str(system), '/dev/block/mmcblk0p41'],
                   check=True, timeout=600)
    shell('sync')
    assert shell('sha256sum /dev/block/mmcblk0p41').split()[0] == manifest['system_sha256']
    subprocess.run(device+['push', str(boot), '/tmp/osprey-new-boot.img'], check=True, timeout=60)
    assert shell('sha256sum /tmp/osprey-new-boot.img').split()[0] == manifest['boot_sha256']
    shell('dd if=/tmp/osprey-new-boot.img of=/dev/block/mmcblk0p31 bs=4096 && sync')
    assert shell('sha256sum /dev/block/mmcblk0p31').split()[0] == manifest['boot_sha256']

result = {'package': package, 'backup_skipped_by_user': True,
          'system_sha256': manifest['system_sha256'],
          'boot_sha256': manifest['boot_sha256'],
          'readback_verified': True, 'userdata_and_recovery_preserved': True}
(work/'flash-result.json').write_text(json.dumps(result, indent=2)+'\n')
print('Flash verified:', work, flush=True)
