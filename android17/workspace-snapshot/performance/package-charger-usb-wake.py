from pathlib import Path
import hashlib
import json
import shutil
import struct
import subprocess

port = Path.home()/'osprey-port'
root = port/'lineage'
out = port/'mainline-a16-out'
canonical = root/'device/motorola/msm8916-common/mainline-boot'
stage = Path(__file__).resolve().parent/'charger-usb-wake'
stage.mkdir(exist_ok=True)
fix = json.loads((canonical/'kernel-artifacts.json').read_text())

def sha(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()

original = canonical/'boot-mainline.img'
assert sha(original) == fix['boot_sha256']
image = out/'arch/arm64/boot/Image.gz'
assert sha(image) == fix['kernel_sha256'], 'Keep the existing matched kernel'
data = original.read_bytes()
offset, page = 512*1024, 2048
assert data[offset:offset+8] == b'ANDROID!'
old_size = struct.unpack_from('<I',data,offset+8)[0]
old_payload = data[offset+page:offset+page+old_size]
assert old_payload.startswith(image.read_bytes())
old_dtb = stage/'previous.dtb'
old_dtb.write_bytes(old_payload[image.stat().st_size:])
assert sha(old_dtb) == fix['dtb_sha256']
dtb = out/'arch/arm64/boot/dts/qcom/msm8916-motorola-osprey-mainline.dtb'
subprocess.run(['dtc','-I','dtb','-O','dts','-s','-o',str(stage/'previous.dts'),str(old_dtb)],
               check=True,stderr=subprocess.DEVNULL)
subprocess.run(['dtc','-I','dtb','-O','dts','-s','-o',str(stage/'current.dts'),str(dtb)],
               check=True,stderr=subprocess.DEVNULL)
assert subprocess.check_output(['fdtget',str(dtb),'/soc@0/i2c@78b5000/charger@6b',
                                'interrupts-extended'],text=True).split()[1:] == ['62','3']
payload = stage/'Image.gz-dtb'
payload.write_bytes(image.read_bytes()+dtb.read_bytes())
inner = stage/'inner-boot.img'
subprocess.run(['python3',str(root/'system/tools/mkbootimg/mkbootimg.py'),
    '--kernel',str(payload),'--header_version','0','--base','0x80000000',
    '--kernel_offset','0x80000','--tags_offset','0x1e00000','--pagesize','2048',
    '--cmdline',fix['cmdline'],'-o',str(inner)],check=True)
boot = stage/'boot.img'
new_data = data[:offset]+inner.read_bytes()
assert len(new_data) <= len(data)
boot.write_bytes(new_data+bytes(len(data)-len(new_data)))
module = out/'drivers/power/supply/fan54046-monitor.ko'
assert (b'vermagic='+fix['kernel_release'].encode()+b' ') in module.read_bytes()
shutil.copy2(module,stage/module.name)
strip = root/'prebuilts/clang/host/linux-x86/clang-r563880c/bin/llvm-strip'
installed = stage/'fan54046-monitor-installed.ko'
subprocess.run([str(strip),'--strip-debug','-o',str(installed),str(module)],check=True)
previous_installed = stage/'previous-module-installed.ko'
subprocess.run([str(strip),'--strip-debug','-o',str(previous_installed),
                str(canonical/'modules/fan54046-monitor.ko')],check=True)
result = {'previous_boot_sha256':fix['boot_sha256'], 'kernel_sha256':sha(image),
          'previous_dtb_sha256':fix['dtb_sha256'], 'dtb_sha256':sha(dtb),
          'boot_sha256':sha(boot),'module_sha256':sha(module),
          'installed_module_sha256':sha(installed), 'kernel_release':fix['kernel_release'],
          'previous_module_sha256':fix['modules']['fan54046-monitor.ko'],
          'previous_installed_module_sha256':sha(previous_installed),
          'kernel_binary_and_cmdline_unchanged':True}
(stage/'manifest.json').write_text(json.dumps(result,indent=2)+'\n')
print(json.dumps(result,indent=2))
