# Autofocus timing and startup enumeration

## Changes

- `SimpleCameraData::focusBuffer`: coarse moves wait 100 ms instead of 150 ms;
  fine moves wait 50 ms instead of 80 ms. Final settled verification stays at
  150 ms. Startup AE convergence, exposure-change rejection, end stops, failure
  handling, local/full fallback and photo capture stabilization are unchanged.
- `CameraController`: null/empty device information is refreshed through the
  currently selected API. All information accessors use that shared check.
  Valid information remains cached; the normal path adds no camera enumeration.
- The scoped library installer waits for both cameras to register before
  returning. Starting the app immediately after a service restart previously
  cached zero cameras and raised `Selected camera is not available: 0` in
  CaptureModule.init. This was an app enumeration failure, with no HAL crash.

## Hardware evidence

`camera-af-settle-cal-comparison.json` covers 8 full-resolution photos in an
A/B/A stationary scene. Median full scan: **2.583 -> 1.948 s** (about 25% less).
Median smoothed, brightness-normalized image-detail score:
0.0261344 -> 0.0262351, within the reference variation. Lens positions 176/192
varied by one fine step in both reference and trial runs.

`camera-af-shorter-distance-ready.log` records scene-change detection and settled
positions 256, 352 and 208 while moving near and far. The user confirmed that
the image regained focus at both distances. `camera-af-shorter-final-photo.json`
is a fully decoded 4152x3120 JPEG after both fixes were installed together.

`camera-af-startup-video-zoom-snapshot.json`: final H.264 1280x720 recording,
546 frames / 21.518944 s, AAC audio, zoom, snapshot during recording and stop
all passed, including complete audio/video decoding.

This establishes the tested scene and distances, not every possible light level
or subject. It does not prove a reduction of the complete JPEG capture/save time.

## Source checks

- `check-camera-af-shorter-settle.py`: 524,288 production timing cases, including
  both move directions, boundary steps and unchanged final settling.
- `check-camera-continuous-af.py`: production scene, exposure, pause and failure
  paths pass.
- `check-camera-lens-session.py`: exact patch reconstruction and production
  open/close/retain wiring pass, including the new timing patch.
- `check-camera-empty-enumeration.py`: 13 production enumeration cases for both
  APIs, null/empty recovery, all information accessors and valid cache reuse.
- Camera2 compiled with the full Java source set, normal JNI, DEX/signing and
  verified zip alignment. After a service restart, the patched app opened camera
  0 and produced preview frames with no new fatal-error dialog.

## Current inputs

Core SHA256: `de12ccc4045b58cb020e6e0b018bf996e8c733eb570644b240b30e1916727b31`

APK SHA256: `5dac104f3a74f9967bb3fdc70295800b7a0c72fa29db3d709b83dac6e06d8425`

`stage-camera-af-startup.py` stages these after checking exact source/binary
hashes and hardware reports. HAL, IPA, JPEG64/RAW64 helpers and debayer algorithms
are unchanged. It updates the canonical core prebuilt, RAW64 runtime manifest,
product core and product APK. This supersedes the APK/core checkpoints described
by the earlier luma and reader-close stages. The live root filesystem is read-only
and SELinux Enforcing. Full `system.img`/ZIP rebuild remains outstanding.
