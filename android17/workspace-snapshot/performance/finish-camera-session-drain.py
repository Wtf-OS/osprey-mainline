from pathlib import Path

p = Path.home() / 'osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
text = p.read_text()
old = '                    mCaptureSession.stopRepeating();\n                    mCaptureSession.abortCaptures();'
assert text.count(old) == 1
text = text.replace(old, '                    mCaptureSession.stopRepeating();')
old = '''            if (mCaptureSession != null) {
                mCaptureSession.abortCaptures();
                mCaptureSession = null;
            }'''
new = '''            if (mIsClosed) return;
            if (mCaptureSession != null) {
                try {
                    mCaptureSession.stopRepeating();
                    mCaptureSession.close();
                } catch (IllegalStateException alreadyClosed) {
                    // A failed session has already been closed by Camera2.
                }
                mCaptureSession = null;
            }'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                        synchronized (mCaptureQueue) {
                            if (mCaptureQueue.getFirst().setCaptureResult(result)'''
new = '''                        synchronized (mCaptureQueue) {
                            if (mCaptureQueue.isEmpty()) return;
                            if (mCaptureQueue.getFirst().setCaptureResult(result)'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''                    synchronized (mCaptureQueue) {
                        if (mCaptureQueue.getFirst().setImage(reader.acquireLatestImage())'''
new = '''                    if (mIsClosed) return;
                    synchronized (mCaptureQueue) {
                        Image image = reader.acquireLatestImage();
                        if (image == null) return;
                        if (mCaptureQueue.isEmpty()) {
                            image.close();
                            return;
                        }
                        if (mCaptureQueue.getFirst().setImage(image)'''
assert text.count(old) == 1
text = text.replace(old, new)
p.write_text(text)
print('Drain preview naturally; handle already-closed sessions and late image callbacks')
