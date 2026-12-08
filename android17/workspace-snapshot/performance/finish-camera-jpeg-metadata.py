from pathlib import Path
import json, subprocess, zipfile, shutil

root = Path('/home/debian/osprey-port/lineage')
p = root / 'packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
s = p.read_text()
old = '''        int width = 0;
        int height = 0;
        int rotation = 0;'''
assert s.count(old) == 1
s = s.replace(old, '''        int width = mCaptureImageReader.getWidth();
        int height = mCaptureImageReader.getHeight();
        int rotation = CameraUtil.getJpegRotation(captureParams.orientation, mCharacteristics);
        final long saveStarted = SystemClock.uptimeMillis();''')
s = s.replace('''            // Get image rotation from EXIF.
            rotation = Exif.getOrientation(exif);''', '''            if (exif.getTagIntValue(ExifInterface.TAG_ORIENTATION) != null) {
                rotation = Exif.getOrientation(exif);
            }
            exif.setTag(exif.buildTag(ExifInterface.TAG_PIXEL_X_DIMENSION, width));
            exif.setTag(exif.buildTag(ExifInterface.TAG_PIXEL_Y_DIMENSION, height));
            exif.setTag(exif.buildTag(ExifInterface.TAG_ORIENTATION,
                    ExifInterface.getOrientationValueForRotation(rotation)));''')
s = s.replace('''                captureParams.callback.onPictureSaved(uriOptional.orNull());''', '''                Log.i(TAG, "JPEG save completed in " +
                        (SystemClock.uptimeMillis() - saveStarted) + " ms");
                captureParams.callback.onPictureSaved(uriOptional.orNull());''')
s = s.replace('''                    mZoomValue = 1f;
                    mCropRegion = cropRegionForZoom(mZoomValue);''', '''                    mCropRegion = cropRegionForZoom(mZoomValue);''')
s = s.replace('''            Log.v(TAG, "Compressing JPEG with software encoder.");''', '''            long encodeStarted = SystemClock.uptimeMillis();
            Log.i(TAG, "Compressing JPEG with software encoder.");''')
s = s.replace('''            buffer.limit(numBytes);''', '''            Log.i(TAG, "JPEG encoding completed in " +
                    (SystemClock.uptimeMillis() - encodeStarted) + " ms, bytes=" + numBytes);
            buffer.limit(numBytes);''')
p.write_text(s)
commands = json.loads(Path('/home/debian/osprey-port/camera-preview-commands.json').read_text())
with open('/home/debian/osprey-port/build-camera-preview-java.log', 'w') as log:
    for i in [17, 18, 19, 20, 21, 22, 25]:
        subprocess.run(commands[i], cwd=root, shell=True, executable='/bin/bash',
                       stdout=log, stderr=subprocess.STDOUT, check=True)
apk = root / 'out/soong/.intermediates/packages/apps/Camera2/Camera2/android_common/Camera2-unsigned.apk'
with zipfile.ZipFile(apk, 'a', compression=zipfile.ZIP_STORED) as z:
    for lib in ['libjni_jpegutil.so', 'libjni_tinyplanet.so']:
        z.write(root / 'out/soong/.intermediates/packages/apps/Camera2/jni' /
                lib.removesuffix('.so') / 'android_product_arm_armv8-a_cortex-a53_shared' / lib,
                'lib/armeabi-v7a/' + lib)
subprocess.run(commands[26], cwd=root, shell=True, executable='/bin/bash', check=True)
shutil.copy2(apk.parent / 'Camera2.apk',
            '/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/performance/Camera2-preview-sessions.apk')
