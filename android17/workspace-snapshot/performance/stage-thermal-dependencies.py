from pathlib import Path
import hashlib
import json
import shutil
import subprocess

root = Path.home()/'osprey-port/lineage'
common = root/'device/motorola/msm8916-common'
product = root/'out/target/product/osprey/system/vendor/lib'
stage = Path(__file__).resolve().parent/'thermal-dependencies'
stage.mkdir(exist_ok=True)
modules = {
    'pixel-power-ext-V1-ndk': 'hardware/google/interfaces/power',
    'pixelatoms-cpp': 'hardware/google/pixel/pixelstats',
}
receipt = {}
for name, relative in modules.items():
    source = (root/'out/soong/.intermediates'/relative/name/
              'android_vendor_arm_armv8-a_cortex-a53_shared'/(name+'.so'))
    assert source.read_bytes()[:5] == b'\x7fELF\x01'
    for destination in (product/source.name, stage/source.name):
        shutil.copy2(source, destination)
    receipt[source.name] = hashlib.sha256(source.read_bytes()).hexdigest()
    print(subprocess.check_output(['readelf','-d',str(source)],text=True))
makefile = common/'mainline.mk'
text = makefile.read_text()
line = 'PRODUCT_PACKAGES += pixel-power-ext-V1-ndk pixelatoms-cpp\n'
if line not in text:
    makefile.write_text(text+'\n# Keep the Pixel thermal HAL dependency closure in repacked products.\n'+line)
(stage/'manifest.json').write_text(json.dumps(receipt,indent=2)+'\n')
print(json.dumps(receipt,indent=2))
