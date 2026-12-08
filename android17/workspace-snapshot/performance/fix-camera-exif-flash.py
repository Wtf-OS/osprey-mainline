from pathlib import Path
import difflib
import subprocess

base = Path('/home/debian/osprey-port')
perf = Path(__file__).resolve().parent
p = base / 'libcamera-osprey/src/android/jpeg/post_processor_jpeg.cpp'
old = p.read_text()
needle = '\texif.setFlash(Exif::Flash::FlashNotPresent);'
assert old.count(needle) == 1
new = old.replace(needle, '''\tuint8_t flashState = resultMetadata->getEntry(ANDROID_FLASH_STATE, &entry) ?
\t\t*entry.data.u8 : ANDROID_FLASH_STATE_READY;
\tint flash = 0;
\tif (flashState == ANDROID_FLASH_STATE_UNAVAILABLE) {
\t\tflash = Exif::FlashNotPresent;
\t} else {
\t\tif (flashState == ANDROID_FLASH_STATE_FIRED ||
\t\t    flashState == ANDROID_FLASH_STATE_PARTIAL)
\t\t\tflash |= Exif::Fired;
\t\tconst uint8_t aeMode = requestMetadata.getEntry(ANDROID_CONTROL_AE_MODE, &entry) ?
\t\t\t*entry.data.u8 : ANDROID_CONTROL_AE_MODE_ON;
\t\tconst uint8_t flashMode = resultMetadata->getEntry(ANDROID_FLASH_MODE, &entry) ?
\t\t\t*entry.data.u8 : ANDROID_FLASH_MODE_OFF;
\t\tif (aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH ||
\t\t    aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE) {
\t\t\tflash |= Exif::ModeAuto;
\t\t\tif (aeMode == ANDROID_CONTROL_AE_MODE_ON_AUTO_FLASH_REDEYE)
\t\t\t\tflash |= Exif::RedEye;
\t\t} else if (aeMode == ANDROID_CONTROL_AE_MODE_ON_ALWAYS_FLASH ||
\t\t\t   flashMode == ANDROID_FLASH_MODE_SINGLE ||
\t\t\t   flashMode == ANDROID_FLASH_MODE_TORCH) {
\t\t\tflash |= Exif::ModeCompulsoryFiring;
\t\t} else {
\t\t\tflash |= Exif::ModeCompulsorySuppression;
\t\t}
\t}
\texif.setFlash(static_cast<Exif::Flash>(flash));''')
(perf / 'post-processor-before-exif-flash.cpp').write_text(old)
p.write_text(new)
(perf / 'camera-exif-flash.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),new.splitlines(True),fromfile='a/src/android/jpeg/post_processor_jpeg.cpp',tofile='b/src/android/jpeg/post_processor_jpeg.cpp')))
subprocess.run([str(base / 'lineage/prebuilts/build-tools/linux-x86/bin/ninja'),'-C',str(base / 'libcamera-a16-build-arm'),'-j4','src/android/libcamera-hal.so'],check=True)
