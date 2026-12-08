from pathlib import Path
import hashlib
import json
import subprocess

stage = Path(__file__).resolve().parent/'charger-usb-wake'
fix = json.loads((stage/'manifest.json').read_text())
adb = [r'C:\Users\mrtol\AppData\Local\Android\Sdk\platform-tools\adb.exe',
       '-s','ZY2223C9DZ']

def shell(command):
    return subprocess.check_output(adb+['shell',command],text=True,timeout=30).strip()

def remote_sha(path):
    return shell('sha256sum '+path).split()[0]

assert shell('getprop ro.product.device') == 'osprey'
assert shell('id -u') == '0'
assert shell('uname -r') == fix['kernel_release']
assert remote_sha('/dev/block/mmcblk0p31') in (fix['previous_boot_sha256'],fix['boot_sha256'])
module_path = '/vendor/lib/modules/fan54046-monitor.ko'
allowed_modules = {fix['previous_installed_module_sha256'],fix['installed_module_sha256']}
receipt = stage/'installed.json'
if receipt.exists():
    previous = json.loads(receipt.read_text())
    assert previous['readback_verified'] and previous['boot_sha256'] == fix['boot_sha256']
    allowed_modules.add(previous['module_sha256'])
assert remote_sha(module_path) in allowed_modules
for name, key, destination in (
        ('boot.img','boot_sha256','/data/local/tmp/boot-usb-wake.img'),
        ('fan54046-monitor-installed.ko','installed_module_sha256',
         '/data/local/tmp/fan54046-monitor-usb-wake.ko')):
    local = stage/name
    assert hashlib.sha256(local.read_bytes()).hexdigest() == fix[key]
    subprocess.run(adb+['push',str(local),destination],check=True,timeout=60)
    assert remote_sha(destination) == fix[key]
try:
    shell('blockdev --setrw /dev/block/mmcblk0p41 && mount -o remount,rw /')
    shell('cp /data/local/tmp/fan54046-monitor-usb-wake.ko '
          '/vendor/lib/modules/.fan54046-monitor-new.ko && '
          'chmod 0644 /vendor/lib/modules/.fan54046-monitor-new.ko && '
          'mv /vendor/lib/modules/.fan54046-monitor-new.ko '+module_path+' && '
          'restorecon '+module_path+' && sync')
    assert remote_sha(module_path) == fix['installed_module_sha256']
finally:
    shell('mount -o remount,ro /; blockdev --setro /dev/block/mmcblk0p41')
shell('dd if=/data/local/tmp/boot-usb-wake.img of=/dev/block/mmcblk0p31 bs=4096 && sync')
assert remote_sha('/dev/block/mmcblk0p31') == fix['boot_sha256']
assert shell('getenforce') == 'Enforcing'
assert shell('blockdev --getro /dev/block/mmcblk0p41') == '1'
(stage/'installed.json').write_text(json.dumps({
    'boot_sha256':fix['boot_sha256'],'module_sha256':fix['installed_module_sha256'],
    'readback_verified':True,'reboot_needed':True,'hardware_wake_verified':False,
},indent=2)+'\n')
print('Boot and module installed and read back; reboot required.')
