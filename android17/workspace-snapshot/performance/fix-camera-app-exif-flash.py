from pathlib import Path
import difflib
import json
import shutil
import subprocess
import zipfile

root = Path('/home/debian/osprey-port/lineage')
perf = Path(__file__).resolve().parent
p = root / 'packages/apps/Camera2/src/com/android/camera/util/ExifUtil.java'
old = p.read_text()
a = old.index('        // Flash mode\n')
b = old.index('\n        // White balance',a)
new = old[:a] + '''        // Requested mode does not prove that the light fired.
        Integer flashState = result.get(CaptureResult.FLASH_STATE);
        if (flashState != null) {
            short flash = ExifInterface.Flash.DID_NOT_FIRE;
            if (flashState == CaptureResult.FLASH_STATE_UNAVAILABLE) {
                flash = ExifInterface.Flash.FUNCTION_NO_FUNCTION;
            } else {
                if (flashState == CaptureResult.FLASH_STATE_FIRED ||
                        flashState == CaptureResult.FLASH_STATE_PARTIAL) {
                    flash |= ExifInterface.Flash.FIRED;
                }
                Integer aeMode = result.get(CaptureResult.CONTROL_AE_MODE);
                Integer flashMode = result.get(CaptureResult.FLASH_MODE);
                if (aeMode != null && (aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH ||
                        aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE)) {
                    flash |= ExifInterface.Flash.MODE_AUTO_MODE;
                    if (aeMode == CaptureResult.CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE) {
                        flash |= ExifInterface.Flash.RED_EYE_REDUCTION_SUPPORT;
                    }
                } else if ((aeMode != null && aeMode == CaptureResult.CONTROL_AE_MODE_ON_ALWAYS_FLASH) ||
                        (flashMode != null && (flashMode == CaptureResult.FLASH_MODE_SINGLE ||
                                flashMode == CaptureResult.FLASH_MODE_TORCH))) {
                    flash |= ExifInterface.Flash.MODE_COMPULSORY_FLASH_FIRING;
                } else if (flashMode != null && flashMode == CaptureResult.FLASH_MODE_OFF) {
                    flash |= ExifInterface.Flash.MODE_COMPULSORY_FLASH_SUPPRESSION;
                }
            }
            addExifTag(ExifInterface.TAG_FLASH, flash);
        }
''' + old[b:]
(perf / 'exif-util-before-flash.java').write_text(old)
p.write_text(new)
(perf / 'camera-app-exif-flash.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/com/android/camera/util/ExifUtil.java',tofile='b/src/com/android/camera/util/ExifUtil.java')))
commands = json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
with open('/home/debian/osprey-port/build-camera-exif-java.log','w') as log:
    for i in [17,18,19,20,21,22,25]:
        subprocess.run(commands[i],cwd=root,shell=True,executable='/bin/bash',stdout=log,stderr=subprocess.STDOUT,check=True)
apk = root / 'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2-unsigned.apk'
with zipfile.ZipFile(apk,'a',compression=zipfile.ZIP_STORED) as z:
    for lib in ['libjni_jpegutil.so','libjni_tinyplanet.so']:
        z.write(root / 'out/soong/.intermediates/packages/apps/Camera2/jni' / lib.removesuffix('.so') / 'android_product_arm_armv8-a_cortex-a53_shared' / lib,'lib/armeabi-v7a/'+lib)
subprocess.run(commands[26],cwd=root,shell=True,executable='/bin/bash',check=True)
shutil.copy2(apk.parent/'Camera2.apk',perf/'Camera2-preview-sessions.apk')
shutil.copy2(apk.parent/'Camera2.apk',root/'out/target/product/osprey/system/product/app/Camera2/Camera2.apk')
