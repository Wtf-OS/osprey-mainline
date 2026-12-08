from pathlib import Path
import hashlib
import json
import re
import shutil
import subprocess
import zipfile

root = Path('/home/debian/osprey-port/lineage')
perf = Path(__file__).resolve().parent
product = root / 'out/target/product/osprey'
hardware = root / 'device/motorola/msm8916-common/mainline-boot'
def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

result = {'libraries': {}, 'system_image_rebuilt': False}
for name, expected_hash in (
        ('libminigbm_gralloc', '3605e30f1d96fc408fe96d33e4c18a70a6b07ebde3267a23364904b08ee2bcf6'),
        ('libminigbm_gralloc_msm', '013393d9b3f161024bd38af0db04f3a9b7b284a462c8a20420b350366063881a')):
    source = root / f'out/soong/.intermediates/external/minigbm/{name}/android_vendor_arm_armv8-a_cortex-a53_shared/{name}.so'
    assert sha(source) == expected_hash, 'Unexpected or diagnostic library: ' + name
    target = product / f'system/vendor/lib/{name}.so'
    shutil.copy2(source, target)
    assert sha(target) == expected_hash
    result['libraries'][name] = sha(target)

module = perf / 'msm-cached-prime-import.ko'
assert sha(module) == '606153599d86ecd97ac5e82ea6199619a626310482b022790afbf46fe1ec9d98'
shutil.copy2(module, hardware / 'modules/msm.ko')
manifest = json.loads((hardware / 'kernel-artifacts.json').read_text())
assert (b'vermagic=' + manifest['kernel_release'].encode() + b' ') in module.read_bytes()
manifest['modules']['msm.ko'] = sha(module)
(hardware / 'kernel-artifacts.json').write_text(json.dumps(manifest, indent=2) + '\n')
variables = (root / 'out/soong/release-config/release_config-lineage_osprey-cp2a.vars').read_text()
clang = re.search(r'^RELEASE_BUILD_CLANG_VERSION :=\$= (\S+)$', variables, re.M)[1]
target = product / 'system/vendor/lib/modules/msm.ko'
subprocess.run([str(root / 'prebuilts/clang/host/linux-x86' / clang / 'bin/llvm-strip'),
                '-o', str(target), '--strip-debug', str(module)], check=True)
result['module_source_sha256'] = sha(module)
result['module_product_sha256'] = sha(target)
result['boot_sha256'] = sha(hardware / 'boot-mainline.img')
assert result['boot_sha256'] == 'db0c41768a277d640881094ac556feaa17405c33a7f4166376e7a399a84af979'
apk = perf / 'Camera2-scoped.apk'
assert sha(apk) == '21748c51ad8203f2ad8e2ad0a25175a3028e3faeb9c037ef85175d0ecba1c35e'
with zipfile.ZipFile(apk) as archive:
    dex = archive.read('classes.dex')
    assert b'JPEG transfer map-ms=' not in dex and b'JPEG copy class=' not in dex
target = product / 'system/product/app/Camera2/Camera2.apk'
shutil.copy2(apk, target)
result['normal_camera_apk_sha256'] = sha(target)
(perf / 'camera-prime-import-product-verification.json').write_text(json.dumps(result, indent=2) + '\n')
print(result)
