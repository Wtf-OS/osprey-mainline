# Explicit capture-reader lifetime

`OneCameraImpl.close()` previously stopped the handler and closed the camera
without closing its ImageReader. Native reader resources were left to GC.
This is a resource-lifetime fix; the live measurements do not prove an unbounded
leak or a whole-capture speed improvement.

The camera device still closes synchronously for the existing open/close lock.
Reader cleanup is queued on the camera handler after current image copying.
ImageReader.close invalidates all acquired images and their ByteBuffers; calling
it directly on the UI thread would race JPEG copying. The capture queue is then
cleared and the handler shuts down. Late result/AF/error callbacks ignore closure.

Background JPEG saving receives captured width/height values and never reads the
closed ImageReader. Already copied JPEG bytes can finish saving after close.

## Checks

- `check-camera-reader-close.py` compiles and runs the production close method
  against an ordered callback queue: four session/abort-error cases, duplicate
  close, copy-before-release and reader-before-thread-shutdown.
- Complete Camera2 Java compilation, DEX, JNI packaging, signing and zip alignment
  use `build-camera-scoped.py` and the cached Android toolchain commands.
- `camera-reader-close-memory-series.json`: five full-resolution rear photos,
  complete JPEG decode and EXIF, close/reopen in one surviving application process.
  PSS varies with GC; it is not used as proof of a leak or a memory reduction.
- `camera-reader-close-video-zoom-snapshot.json`: recording, zoom, snapshot/stop,
  audio/video streams and complete decoding.
- `camera-reader-close-front.json`: two front-camera JPEGs at its declared
  maximum 2552x1920, complete decode/EXIF and shrinking request crop with zoom.
  A previous probe incorrectly expected raw-sensor width 2560, and then selected
  the rear static metadata block; both probe assumptions were corrected.

Installed/staged APK SHA256:
`629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2`.

`stage-camera-reader-close.py` stages the checked APK after verifying the source,
binary and device reports. `stage-msm-prime-import.py` describes the earlier APK
checkpoint; apply this later stage after it. The package builder rejects an old
system.img until its APK/library inputs match. No full system image rebuild yet.

## Remaining capture delay

The current scene is nearly black and cannot calibrate shorter lens settling
times. Logs show a full startup AF sweep; a shutter press during that sweep
waits for focus. One measured return-to-preview was 3,898 ms, with final JPEG
saving completing in 410 ms. This must not be confused with the settled-focus
1.3–2.0 second capture samples. Lens timing changes require a lit detail target.
