"""Check the JPEG-only completion path without changing device-close draining."""
from pathlib import Path

source = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java').read_text()
body = source[source.index('    private void onCaptureCompleted(InFlightCapture capture)'):
              source.index('    private static void writeDngBytesAndClose')]
assert 'abortCaptures' not in body and 'stopRepeating' not in body
assert body.index('acquireJpegBytesAndClose(capture.image)') < body.index('AsyncTask.SERIAL_EXECUTOR.execute') < body.index('restorePreview();')
assert 'java.util.Collections.singletonList(\n                            mCaptureImageReader.getSurface())' in source
assert 'if (mCaptureBusy || mIsClosed)' in source
# Closing the device still drains requests; only completed JPEGs skip that work.
assert 'mCaptureSession.abortCaptures()' in source
print('JPEG-only completion, capture guard, buffer release, async save and device-close drain checks passed')
