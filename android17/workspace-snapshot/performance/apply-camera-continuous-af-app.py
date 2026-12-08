from pathlib import Path
import difflib

perf = Path(__file__).resolve().parent
root = Path('/home/debian/osprey-port/lineage/packages/apps/Camera2')
path = root/'src/com/android/camera/one/v2/OneCameraImpl.java'
before = path.read_text()
s = before

def change(old, new):
    global s
    assert s.count(old) == 1, old
    s = s.replace(old, new)

def method(signature):
    start = s.index(signature)
    first = s.index('{', start)
    depth, end = 1, first + 1
    while depth:
        depth += (s[end] == '{') - (s[end] == '}')
        end += 1
    return start, end, s[start:end]

change('    private int mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;', '''    private final int mDefaultAFMode;
    private int mControlAFMode;
    private boolean mWaitForAfLock;
    private CaptureRequest mAfCaptureRequest;
    private long mAfCaptureFrameNumber = Long.MAX_VALUE;
    private Runnable mAfCaptureTimeout;''')
change('''            mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;
            repeatingPreview(null);''', '''            if (mIsClosed) return;
            mControlAFMode = mDefaultAFMode;
            if (!mCaptureBusy && !mStillSession && mCaptureSession != null) {
                sendAfTrigger(CameraMetadata.CONTROL_AF_TRIGGER_CANCEL);
                repeatingPreview(null);
            }''')
change('''        mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;
        mDevice = device;''', '''        mDefaultAFMode = preferredAfMode(characteristics);
        mControlAFMode = mDefaultAFMode;
        mDevice = device;''')
helper = '''    private static int preferredAfMode(CameraCharacteristics characteristics) {
        int fallback = CameraMetadata.CONTROL_AF_MODE_OFF;
        int[] modes = characteristics.get(CameraCharacteristics.CONTROL_AF_AVAILABLE_MODES);
        if (modes != null) {
            for (int mode : modes) {
                if (mode == CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE) return mode;
                if (mode == CameraMetadata.CONTROL_AF_MODE_AUTO) fallback = mode;
            }
        }
        return fallback;
    }

    private void cancelAfCaptureWait() {
        mWaitForAfLock = false;
        mTakePictureWhenLensIsStopped = false;
        mAfCaptureRequest = null;
        mAfCaptureFrameNumber = Long.MAX_VALUE;
        if (mAfCaptureTimeout != null) mCameraHandler.removeCallbacks(mAfCaptureTimeout);
        mAfCaptureTimeout = null;
    }

    private boolean sendAfTrigger(int trigger) {
        if (mIsClosed || mStillSession || mCaptureSession == null || mPreviewSurface == null) return false;
        try {
            CaptureRequest.Builder builder = mDevice.createCaptureRequest(CameraDevice.TEMPLATE_PREVIEW);
            builder.addTarget(mPreviewSurface);
            addBaselineCaptureKeysToRequest(builder);
            builder.set(CaptureRequest.CONTROL_AF_TRIGGER, trigger);
            CaptureRequest request = builder.build();
            if (mWaitForAfLock && trigger == CameraMetadata.CONTROL_AF_TRIGGER_START) {
                mAfCaptureRequest = request;
                mAfCaptureFrameNumber = Long.MAX_VALUE;
            }
            mCaptureSession.capture(request, mCaptureCallback, mCameraHandler);
            return true;
        } catch (CameraAccessException | IllegalStateException | IllegalArgumentException e) {
            Log.e(TAG, "Could not send AF trigger", e);
            return false;
        }
    }

'''
change('    /**\n     * Take picture, initiating an auto focus scan if needed.', helper + '    /**\n     * Take picture, initiating an auto focus scan if needed.')
a, b, body = method('    public void takePicture(')
old = body
body = body.replace('public void takePicture(', 'private void takePictureOnHandler(', 1)
body = body.replace('        mCaptureBusy = true;', '        mCameraHandler.removeCallbacks(mReturnToContinuousAFRunnable);\n        mCaptureBusy = true;', 1)
start = body.index('        // This class implements a very simple version of AF,')
body = body[:start] + '''        if (mControlAFMode != CameraMetadata.CONTROL_AF_MODE_OFF) {
            mWaitForAfLock = true;
            mTakePictureWhenLensIsStopped = true;
            mAfCaptureTimeout = () -> {
                if (!mWaitForAfLock || mIsClosed) return;
                restorePreview();
                params.callback.onPictureTakingFailed();
            };
            if (sendAfTrigger(CameraMetadata.CONTROL_AF_TRIGGER_START)) {
                mCameraHandler.postDelayed(mAfCaptureTimeout, 6000);
            } else {
                restorePreview();
                params.callback.onPictureTakingFailed();
            }
        } else {
            takePictureNow(params, session);
        }
    }'''
wrapper = '''    public void takePicture(final PhotoCaptureParameters params, final CaptureSession session) {
        mCameraHandler.post(() -> takePictureOnHandler(params, session));
    }

'''
s = s[:a] + wrapper + body + s[b:]
change('''                    autofocusStateChangeDispatcher(result);
                    // This checks''', '''                    if (request == mAfCaptureRequest) mAfCaptureFrameNumber = result.getFrameNumber();
                    autofocusStateChangeDispatcher(result);
                    // This checks''')
change('''            if (mTakePictureWhenLensIsStopped && lensIsStopped) {'''.lstrip(), '''if (mTakePictureWhenLensIsStopped && lensIsStopped &&
                (!mWaitForAfLock || (result.getFrameNumber() >= mAfCaptureFrameNumber &&
                 (resultAFState == AutoFocusState.ACTIVE_FOCUSED || resultAFState == AutoFocusState.ACTIVE_UNFOCUSED)))) {''')
change('''            mCameraHandler.post(mTakePictureRunnable);
            mTakePictureWhenLensIsStopped = false;''', '''            cancelAfCaptureWait();
            mCameraHandler.post(mTakePictureRunnable);''')
change('''    private void restorePreview() {
        mStillSession = false;''', '''    private void restorePreview() {
        cancelAfCaptureWait();
        mControlAFMode = mDefaultAFMode;
        mStillSession = false;''')
change('''                    mCropRegion = cropRegionForZoom(mZoomValue);
                    boolean success = repeatingPreview(null);''', '''                    mCropRegion = cropRegionForZoom(mZoomValue);
                    if (mCaptureBusy && mControlAFMode == CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE &&
                            !sendAfTrigger(CameraMetadata.CONTROL_AF_TRIGGER_CANCEL)) {
                        listener.onSetupFailed();
                        return;
                    }
                    boolean success = repeatingPreview(null);''')
change('''        mIsClosed = true;
        mCameraThread.quitSafely();''', '''        mIsClosed = true;
        cancelAfCaptureWait();
        mCameraThread.quitSafely();''')
a, b, body = method('    public void triggerFocusAndMeterAtPoint(')
inner = body[body.index('{')+1:body.rindex('}')]
body = '''    public void triggerFocusAndMeterAtPoint(float nx, float ny) {
        mCameraHandler.post(() -> {
            if (mIsClosed || mCaptureBusy || mStillSession) return;
''' + inner + '''        });
    }'''
s = s[:a] + body + s[b:]
a, b, body = method('    private void sendAutoFocusTriggerCaptureRequest(')
anchor = '''            mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;'''
assert body.count(anchor) == 1
body = body.replace(anchor, '''            mControlAFMode = mDefaultAFMode;
            if (mControlAFMode == CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE) {
                if (!sendAfTrigger(CameraMetadata.CONTROL_AF_TRIGGER_CANCEL) ||
                        !sendAfTrigger(CameraMetadata.CONTROL_AF_TRIGGER_START)) return;
                repeatingPreview(tag);
                resumeContinuousAFAfterDelay(FOCUS_HOLD_MILLIS);
                return;
            }''')
body = body.replace('builder.set(CaptureRequest.CONTROL_AF_TRIGGER, CameraMetadata.CONTROL_AF_TRIGGER_START);',
                    'builder.set(CaptureRequest.CONTROL_AF_TRIGGER, mControlAFMode == CameraMetadata.CONTROL_AF_MODE_OFF ?\n                    CameraMetadata.CONTROL_AF_TRIGGER_IDLE : CameraMetadata.CONTROL_AF_TRIGGER_START);')
s = s[:a] + body + s[b:]
backup = perf/'continuous-af-before-OneCameraImpl.java'
assert not backup.exists(), 'One-shot script'
backup.write_text(before)
(perf/'camera-continuous-af-app.patch').write_text(''.join(difflib.unified_diff(before.splitlines(True), s.splitlines(True),
                fromfile='a/'+str(path.relative_to(root)),tofile='b/'+str(path.relative_to(root)))))
path.write_text(s)
print('Camera2 CAF selection, capture-lock fencing, bounded wait and preview-only focus controls applied')
