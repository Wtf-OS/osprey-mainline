from pathlib import Path

p = Path.home() / 'osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java'
text = p.read_text()
old = '                // AF state information is sometimes available 1 frame before'
new = '''                @Override
                public void onCaptureFailed(CameraCaptureSession session, CaptureRequest request,
                        android.hardware.camera2.CaptureFailure failure) {
                    if (request.getTag() != RequestTag.CAPTURE) return;
                    synchronized (mCaptureQueue) {
                        if (mCaptureQueue.isEmpty()) return;
                        InFlightCapture capture = mCaptureQueue.removeFirst();
                        if (capture.image != null) capture.image.close();
                        capture.parameters.callback.onPictureTakingFailed();
                    }
                    restorePreview();
                }

                // AF state information is sometimes available 1 frame before'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''            mCaptureSession.capture(request, mCaptureCallback, mCameraHandler);
        } catch (CameraAccessException | IllegalStateException e) {'''
new = '''            synchronized (mCaptureQueue) {
                mCaptureQueue.add(new InFlightCapture(params, session));
            }
            mCaptureSession.capture(request, mCaptureCallback, mCameraHandler);
        } catch (CameraAccessException | IllegalStateException e) {
            synchronized (mCaptureQueue) {
                if (!mCaptureQueue.isEmpty()) mCaptureQueue.removeLast();
            }'''
assert text.count(old) == 1
text = text.replace(old, new)
old = '''        synchronized (mCaptureQueue) {
            mCaptureQueue.add(new InFlightCapture(params, session));
        }
    }

    @Override
    public void startPreview'''
assert text.count(old) == 1
text = text.replace(old, '''    }

    @Override
    public void startPreview''')
# The sensor supports a triggered scan, not continuous-picture autofocus.
text = text.replace('mControlAFMode = CameraMetadata.CONTROL_AF_MODE_CONTINUOUS_PICTURE;',
                    'mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;')
p.write_text(text)
print('Capture queue is registered before submission; failed shots restore preview')
