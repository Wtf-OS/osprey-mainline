# Android 17 camera: zoom and saving

## Implemented and deployed

- Native digital zoom through ScalerCrop, 1–4x. User confirmed pinch zoom changes the frame.
- Keep the zoom value when restoring preview after a still photo.
- JPEG dimensions and orientation tags for the software YUV encoder.
- Save encoded JPEG bytes with EXIF directly, avoiding a full bitmap decode and second lossy JPEG compression.
- Publish width, height and orientation in MediaStore.
- Remove duplicate gallery entries without scheduling deletion of their shared image file.
- Repair URI mapping during gallery replacement/removal; return the saved content URI from a capture session.
- Send libcamera messages to Android logcat using the existing syslog backend.
- Forward face detection controls only when the camera supports them.

The Camera2 APK and coherent installed libcamera runtime were deployed over USB. The runtime was copied to the canonical device prebuilts. Source patches are exported beside this report. Changes are not committed by this task.

## Measurements on hardware

Before direct JPEG saving: encode 2949 ms, save 3005 ms.

After direct saving and gallery fix, three consecutive rear photographs:

| File | Encode | Save |
| --- | ---: | ---: |
| IMG_20261013_191701.jpg | 2796 ms | 791 ms |
| IMG_20261013_191720.jpg | 2649 ms | 319 ms |
| IMG_20261013_191729.jpg | 2699 ms | 1235 ms |

All three remained on the phone. Earlier tests exposed duplicate removal deleting the previous file; that behavior was fixed before this series. A pulled JPEG decoded successfully at 4152×3120 with matching EXIF dimensions. These are stage timings, not total shutter latency: autofocus and sensor mode switching add time.

Front photograph IMG_20261013_191907.jpg decoded successfully at 2552×1920. Encoding took 963 ms and saving 377 ms.

Leaving the camera for Home and returning produced a working 1272×720 preview without restarting the provider. Abrupt APK updates and diagnostic provider restarts exposed additional restart failures; they are not considered exhaustively resolved.

The assert-based test in check-filmstrip-map.py compiles the actual FilmstripItemList class with minimal Android stubs. It verifies replacement, duplicate removal, last-item removal and invalid-index behavior; passed.

## Still incomplete

- Recording a short 1080p clip produced H.264 plus AAC, but only 6 video frames (0.829 s video versus 2.475 s audio). It is not acceptable normal recording yet. The 1080p path selects full 4160×3120 raw sensor capture and software ISP.
- Rear JPEG encoding still takes about 2.7 s. Saving is faster, but the whole capture is not instantaneous.
- Matching saved-photo zoom to preview, portrait/landscape rotation on both cameras, forced/automatic flash and prolonged video remain to be checked.
- Native HAL JPEG delivery for other camera applications is not confirmed fixed; Camera2 still captures YUV and uses its existing native JPEG encoder.

SELinux remained Enforcing. The system remount installer restores read-only mounting after runtime replacement. No phone data was wiped.

## Follow-up: aligned video modes and JPEG copies

The rear sensor now has stock-derived 1936x1080 and 1296x720 raw modes. The extra horizontal pixels provide the software debayer guard while keeping the sensor width divisible by 16. The first +8-pixel experiment stalled in 720p with VFE RDI overflow; it was replaced by the aligned +16-pixel variant. Original full-resolution and 1280x720 modes remain available.

The aligned module was built against the exact running kernel, loaded in RAM, verified with a rear 720p clip and three full-resolution stills, then installed at `/vendor/lib/modules/s5k3m2.ko`. Its SHA-256 matches the staged module. The canonical `mainline-boot/modules/s5k3m2.ko` was updated too. The original phone module is retained at `/data/local/tmp/s5k3m2-before-video.ko`. A full reboot and rear 1080p regression check remain outstanding.

Reloading only the rear sensor changed camera enumeration: front became ID 0 and rear ID 1. The early 1080p samples must not be treated as a controlled rear-versus-rear comparison. The following 720p measurements used the rear sensor, confirmed by HAL logs:

| AVC preset | Frames | Video duration | Mean FPS | Audio duration |
| --- | ---: | ---: | ---: | ---: |
| Normal | 99 | 9.848 s | 10.05 | 10.325 s |
| Fastest | 163 | 12.666 s | 12.87 | 12.736 s |

The one-line AVC speed change is in frameworks/av and exported as `camera-fast-avc.patch`. The rebuilt library is temporarily bind-mounted over the running swcodec library; the signed APEX was not modified. Reboot restores the original codec. This trades compression efficiency for speed and is not yet a normal 30fps video solution. Venus modules are built, but the running probe device tree disables Venus; firmware and Codec2 integration remain to be completed.

JPEG row copying now uses memcpy for contiguous samples, a fixed-stride loop for interleaved chroma, and memset for edge padding. The actual header passed comparisons for rotations 0/90/180/270, cropped/uncropped input, strides 1/2/3 and repeated edge rows. The rebuilt JNI is embedded in the installed Camera2 APK.

Three later rear photographs encoded in 1769 / 1426 / 1463 ms and saved in 719 / 571 / 957 ms. All three files remained present. The pulled first JPEG decoded at 4152x3120. These are current-scene measurements, not a controlled same-frame comparison with the earlier JPEGs. Total shutter time still includes autofocus and mode switching.

Installing the APK while a previous camera session was active exposed a dequeue-EBUSY loop; restarting only the provider restored the photo preview. Session close/reopen behavior still needs repair. SELinux is Enforcing and the root filesystem was confirmed read-only after the module installation.
