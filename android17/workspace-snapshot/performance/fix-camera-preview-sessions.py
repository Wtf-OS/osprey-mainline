from pathlib import Path

root = Path.home() / 'osprey-port/lineage/packages/apps/Camera2'
base = root / 'src/com/android/camera/one/v2'

def replace(path, old, new):
    text = path.read_text()
    assert text.count(old) == 1, (path, old[:80])
    path.write_text(text.replace(old, new))

proxy = base / 'camera2proxy/AndroidCameraDeviceProxy.java'
replace(proxy, '    @Override\n    public String getId()', '''    public CameraDevice getCameraDevice() {
        return mCameraDevice;
    }

    @Override
    public String getId()''')

factory = base / 'SimpleOneCameraFactory.java'
replace(factory, '        final Lifetime lifetime = new Lifetime();', '''        // SoftISP must not process the still-image resolution on every preview frame.
        if ("osprey".equals(Build.DEVICE) && Build.VERSION.SDK_INT >= 37
                && device instanceof com.android.camera.one.v2.camera2proxy.AndroidCameraDeviceProxy) {
            android.hardware.camera2.CameraManager manager =
                    (android.hardware.camera2.CameraManager) AndroidContext.instance().get()
                            .getSystemService(android.content.Context.CAMERA_SERVICE);
            try {
                return new OneCameraImpl(
                        ((com.android.camera.one.v2.camera2proxy.AndroidCameraDeviceProxy) device)
                                .getCameraDevice(),
                        manager.getCameraCharacteristics(device.getId()), pictureSize,
                        flashSetting, exposureSetting);
            } catch (android.hardware.camera2.CameraAccessException e) {
                throw new IllegalStateException("Cannot read camera characteristics", e);
            }
        }
        final Lifetime lifetime = new Lifetime();''')

impl = base / 'OneCameraImpl.java'
replace(impl, '    private CameraCaptureSession mCaptureSession;', '''    private CameraCaptureSession mCaptureSession;
    private CaptureReadyCallback mPreviewReadyCallback;
    private boolean mStillSession;
    private volatile boolean mCaptureBusy;
    private final com.android.camera.async.Observable<PhotoCaptureParameters.Flash> mFlashSetting;
    private final com.android.camera.async.Observable<Integer> mExposureSetting;''')
replace(impl, 'OneCameraImpl(CameraDevice device, CameraCharacteristics characteristics, Size pictureSize) {', '''OneCameraImpl(CameraDevice device, CameraCharacteristics characteristics, Size pictureSize,
            com.android.camera.async.Observable<PhotoCaptureParameters.Flash> flashSetting,
            com.android.camera.async.Observable<Integer> exposureSetting) {
        mFlashSetting = flashSetting;
        mExposureSetting = exposureSetting;
        mControlAFMode = CameraMetadata.CONTROL_AF_MODE_AUTO;''')
replace(impl, '        if (mTakePictureWhenLensIsStopped) {', '        if (mCaptureBusy || mIsClosed) {')
replace(impl, '        // Not ready until the picture comes back.', '''        mCaptureBusy = true;
        // Not ready until the picture comes back.''')
replace(impl, '    public void takePictureNow(PhotoCaptureParameters params, CaptureSession session) {', '''    public void takePictureNow(final PhotoCaptureParameters params, final CaptureSession session) {
        if (mIsClosed) {
            return;
        }
        if (!mStillSession) {
            mCameraHandler.post(() -> {
                if (mIsClosed) return;
                try {
                    mCaptureSession.stopRepeating();
                    mCaptureSession.abortCaptures();
                    mDevice.createCaptureSession(java.util.Arrays.asList(
                            mPreviewSurface, mCaptureImageReader.getSurface()),
                            new CameraCaptureSession.StateCallback() {
                        @Override
                        public void onConfigured(CameraCaptureSession captureSession) {
                            if (mIsClosed) {
                                captureSession.close();
                                return;
                            }
                            mCaptureSession = captureSession;
                            mStillSession = true;
                            // Prime exposure after the sensor mode changes, before taking the shot.
                            repeatingPreview(null);
                            mCameraHandler.postDelayed(() -> takePictureNow(params, session), 500);
                        }

                        @Override
                        public void onConfigureFailed(CameraCaptureSession captureSession) {
                            restorePreview();
                            params.callback.onPictureTakingFailed();
                        }
                    }, mCameraHandler);
                } catch (CameraAccessException | IllegalStateException e) {
                    Log.e(TAG, "Could not switch to still capture", e);
                    restorePreview();
                    params.callback.onPictureTakingFailed();
                }
            });
            return;
        }''')
replace(impl, '            addBaselineCaptureKeysToRequest(builder);\n\n            // Enable lens-shading', '''            addBaselineCaptureKeysToRequest(builder);
            builder.set(CaptureRequest.NOISE_REDUCTION_MODE,
                    CameraMetadata.NOISE_REDUCTION_MODE_HIGH_QUALITY);
            switch (mFlashSetting.get()) {
                case ON:
                    builder.set(CaptureRequest.CONTROL_AE_MODE,
                            CameraMetadata.CONTROL_AE_MODE_ON_ALWAYS_FLASH);
                    break;
                case AUTO:
                    builder.set(CaptureRequest.CONTROL_AE_MODE,
                            CameraMetadata.CONTROL_AE_MODE_ON_AUTO_FLASH);
                    break;
                default:
                    builder.set(CaptureRequest.CONTROL_AE_MODE, CameraMetadata.CONTROL_AE_MODE_ON);
                    break;
            }

            // Enable lens-shading''')
replace(impl, '        } catch (CameraAccessException e) {\n            Log.e(TAG, "Could not access camera for still image capture.");\n            broadcastReadyState(true);', '''        } catch (CameraAccessException | IllegalStateException e) {
            Log.e(TAG, "Could not access camera for still image capture.");
            restorePreview();''')
replace(impl, '        mPreviewSurface = previewSurface;\n        setupAsync', '        mPreviewSurface = previewSurface;\n        mPreviewReadyCallback = listener;\n        setupAsync')
replace(impl, '        return Size.convert(config.getOutputSizes(SurfaceTexture.class));', '''        // Use a near-native binned sensor size so the software ISP does not crop the field of view.
        for (android.util.Size size : config.getOutputSizes(SurfaceTexture.class)) {
            if (size.getWidth() == 1280 && size.getHeight() == 960) {
                return new Size[] { new Size(1280, 960) };
            }
        }
        return Size.convert(config.getOutputSizes(SurfaceTexture.class));''')
replace(impl, '            outputSurfaces.add(mCaptureImageReader.getSurface());', '''            // Full-resolution output exists only during a still-capture session.''')
replace(impl, '                    mCaptureSession = session;\n                    mAFRegions', '                    if (mIsClosed) { session.close(); return; }\n                    mCaptureSession = session;\n                    mStillSession = false;\n                    mAFRegions')
replace(impl, '                    if (success) {\n                        listener.onReadyForCapture();', '                    if (success) {\n                        mCaptureBusy = false;\n                        broadcastReadyState(true);\n                        listener.onReadyForCapture();')
replace(impl, '        // Enable face detection\n        builder.set(CaptureRequest.STATISTICS_FACE_DETECT_MODE,\n                CaptureRequest.STATISTICS_FACE_DETECT_MODE_FULL);\n        builder.set(CaptureRequest.CONTROL_SCENE_MODE,\n                CaptureRequest.CONTROL_SCENE_MODE_FACE_PRIORITY);', '''        builder.set(CaptureRequest.CONTROL_AE_EXPOSURE_COMPENSATION, mExposureSetting.get());
        builder.set(CaptureRequest.STATISTICS_FACE_DETECT_MODE,
                CaptureRequest.STATISTICS_FACE_DETECT_MODE_OFF);''')
replace(impl, '        broadcastReadyState(true);\n        capture.parameters.callback.onPictureTaken(capture.session);', '        restorePreview();\n        capture.parameters.callback.onPictureTaken(capture.session);')
replace(impl, '    private void onCaptureCompleted(InFlightCapture capture) {', '''    private void restorePreview() {
        mStillSession = false;
        if (!mIsClosed) setupAsync(mPreviewSurface, mPreviewReadyCallback);
    }

    private void onCaptureCompleted(InFlightCapture capture) {''')
print('Camera2: preview-only session, full-resolution JPEG session on shutter, then restore preview')
