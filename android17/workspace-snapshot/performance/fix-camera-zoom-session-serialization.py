from pathlib import Path
import difflib
p=Path('/home/debian/osprey-port/lineage/packages/apps/Camera2/src/com/android/camera/one/v2/OneCameraImpl.java')
perf=Path(__file__).resolve().parent
s=p.read_text();old=s
needle='''    public void setZoom(float zoom) {
        mZoomValue = zoom;
        mCropRegion = cropRegionForZoom(zoom);
        repeatingPreview(null);
    }'''
replacement='''    public void setZoom(float zoom) {
        mCameraHandler.post(() -> {
            if (mIsClosed) return;
            mZoomValue = zoom;
            mCropRegion = cropRegionForZoom(zoom);
            // The JPEG-only session has no preview surface; setup applies the latest zoom.
            if (!mCaptureBusy && !mStillSession && mCaptureSession != null) {
                repeatingPreview(null);
            }
        });
    }'''
assert s.count(needle)==1
s=s.replace(needle,replacement)
(perf/'OneCameraImpl-before-zoom-serialization.java').write_text(old)
p.write_text(s)
(perf/'camera-zoom-session-serialization.patch').write_text(''.join(difflib.unified_diff(old.splitlines(True),s.splitlines(True),fromfile='a/src/com/android/camera/one/v2/OneCameraImpl.java',tofile='b/src/com/android/camera/one/v2/OneCameraImpl.java')))
print('Zoom serialized with camera lifecycle; latest zoom retained during still capture.')
