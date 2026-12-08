# Streaming luma denoise

Accepted for lower scratch memory and filter CPU cost. This does not establish
a faster complete photo capture.

The existing box downscale, bilinear upscale and threshold blend are preserved.
The upscale now produces two rows which are blended immediately, instead of
materializing a second complete luma plane. Tiny dimensions retain the original
libyuv path because its filter reduction differs from the row kernel.

## Evidence

- `camera-luma-row-stream-components.log`: 7,988 exact scalar/NEON, separate/in-place,
  padded and real-size cases, including edge dimensions and canaries.
- At 4152x3120, scratch falls from 16,217,760 to 3,246,880 bytes. The isolated
  filter measured 64,435 to 49,137 microseconds; this is not shutter latency.
- `camera-luma-row-stream-isp-verification.json`: 320 complete ISP frames per build,
  80 whole-image hashes identical, fast/HQ, zoomed/full frame and four Bayer patterns.
- `camera-luma-row-stream-decision.json`: twelve alternating live 13 MP photos.
  Baseline median 1,389.5 ms; new median 1,447 ms. Means 1,460.7 and 1,429.3 ms.
  The variation does not prove an improvement in whole-capture speed.
- `camera-luma-row-stream-video-zoom-snapshot.json`: zoom, video snapshot and stop;
  H.264 1280x720, 477 frames / 19.297556 s, AAC audio, full A/V decode passed.

## Integration

`stage-camera-luma-row-stream.py` validates unchanged RAW64 generated source
sections, source/binary hashes, full ISP equality and the video report. It updates
the canonical libcamera prebuilt, product tree and RAW64 runtime manifest.
HAL, IPA, base library, RAW64 and JPEG64 helper binaries are unchanged.

Installed core SHA256:
`51861a7b30bc4ec178ecd602148a8301d2c810fa1c9bbd544b7c5e1157ea9df9`.

The live phone is updated. `system.img` has not been rebuilt; the package builder
must reject the old image until its camera inputs match. The original library
and source checkpoint remain available for controlled rollback.
