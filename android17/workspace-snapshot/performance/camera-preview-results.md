# Camera preview optimization (Android 17, osprey)

Implemented in Camera2 and libcamera sources and deployed to ZY2223C9DZ.

## Changes

- Camera2 uses a preview-only session at 1272x720, matching the rear sensor's 1280x720 mode after Bayer borders. A 1280x960 request cropped the full-resolution sensor mode.
- Full-resolution still capture uses a separate session with one YUV output. The existing app encoder writes JPEG; no full-resolution preview runs alongside it.
- Drain the full-resolution session before encoding and restore preview after saving.
- Include the existing JNI encoders in updated APKs.
- Reduce raw/output buffer defaults from four to two.
- Stop raw capture before draining ISP workers; cancel pending request metadata when stopping.
- Preserve a settled lens position across stream restarts. Manual focus remains available; continuous refocusing after scene changes has not been evaluated.
- Correct mapped stream source selection for internal JPEG sources (the active still path uses YUV).

## Device observations

- Original continuously configured 13 MP preview: approximately 2.6 FPS.
- Final 1272x720 preview: 163 frames over 10.40 seconds = 15.7 FPS.
- Camera2 PID 5226 remained alive across two saved photos and returned to preview.
- Saved images: IMG_20261013_185336.jpg, IMG_20261013_185402.jpg.
- Latest pulled JPEG verified as 4152x3120 (about 13 MP).
- SELinux Enforcing; root filesystem read-only after installation.
- Last observed full-resolution capture took about 10 seconds from shutter to restored preview. Full-resolution processing remains CPU intensive.

## Artifacts

- camera2-preview-sessions.patch: Camera2 source diff.
- libcamera-preview-sessions.patch: native source diff.
- Camera2-preview-sessions.apk: deployed APK with JNI encoders.
- camera-runtime-preview/: matching installed libcamera runtime libraries.
- camera-preview-full-resolution.jpg: latest captured image.

No complete ROM rebuild, video check, front-camera regression check, long-duration stability run, or matched-scene image-quality comparison was performed. Source prebuilts were updated for subsequent ROM builds. Changes are not committed or pushed in this task.
