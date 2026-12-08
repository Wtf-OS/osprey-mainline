from pathlib import Path
import difflib
import hashlib
import shutil

perf = Path(__file__).resolve().parent
source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
before = source.read_text()
backup = perf / 'OneCameraImpl-before-reader-close.java'
assert not backup.exists(), 'Preserve first source checkpoint'
assert 'mCaptureImageReader.close();' not in before
after = before
old = '''        mCameraThread.quitSafely();
        mDevice.close();'''
new = '''        mDevice.close();
        // Run after image callbacks finish copying; close invalidates their ByteBuffers.
        mCameraHandler.post(() -> {
            mCaptureImageReader.close();
            synchronized (mCaptureQueue) {
                mCaptureQueue.clear();
            }
            mCameraThread.quitSafely();
        });'''
assert after.count(old) == 1
after = after.replace(old, new)
for signature in (
        'Surface target, long frameNumber) {',
        'CaptureRequest request, TotalCaptureResult result) {',
        'private void failCapture(CaptureRequest request) {',
        'private void autofocusStateChangeDispatcher(CaptureResult result) {'):
    assert after.count(signature) == 1, signature
    after = after.replace(signature, signature + '\n                    if (mIsClosed) return;' if signature.startswith(('Surface', 'CaptureRequest')) else signature + '\n        if (mIsClosed) return;')
old = '''CaptureSession session, CaptureResult result) {
        int heading = captureParams.heading;
        int width = mCaptureImageReader.getWidth();
        int height = mCaptureImageReader.getHeight();'''
new = '''CaptureSession session, CaptureResult result, int width, int height) {
        int heading = captureParams.heading;'''
assert after.count(old) == 1
after = after.replace(old, new)
old = '            byte[] imageBytes = acquireJpegBytesAndClose(capture.image);'
new = '''            int width = mCaptureImageReader.getWidth();
            int height = mCaptureImageReader.getHeight();
            byte[] imageBytes = acquireJpegBytesAndClose(capture.image);'''
assert after.count(old) == 1
after = after.replace(old, new)
old = '                            capture.totalCaptureResult));'
assert after.count(old) == 1
after = after.replace(old, '                            capture.totalCaptureResult, width, height));')
backup.write_text(before)
apk = perf / 'Camera2-scoped.apk'
assert hashlib.sha256(apk.read_bytes()).hexdigest() == '21748c51ad8203f2ad8e2ad0a25175a3028e3faeb9c037ef85175d0ecba1c35e'
shutil.copy2(apk, perf / 'Camera2-before-reader-close.apk')
source.write_text(after)
(perf / 'camera-reader-close.patch').write_text(''.join(difflib.unified_diff(
    before.splitlines(True), after.splitlines(True), fromfile='a/src/com/android/camera/one/v2/OneCameraImpl.java',
    tofile='b/src/com/android/camera/one/v2/OneCameraImpl.java')))
