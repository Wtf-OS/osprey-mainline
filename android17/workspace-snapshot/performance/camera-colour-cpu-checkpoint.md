# Colour conversion comparison completed

The approval quota cleared; the guarded WSL/build/install operation subsequently succeeded through the normal approved tool path. The earlier refusal did not execute its command and no alternate path bypassed it.

## Current verified production state

- Fused NEON colour correction and NV12 conversion retained in libcamera software ISP. Corrected RGB stays in registers; later luma scratch is overwritten before read. Existing quality filters, matrix, dimensions and fallback conversion are preserved.
- Final compile-time matrix/alpha and signed-intermediate bounds assertions compiled. Actual production extraction passed 455 guarded ARM cases against the actual vendor libyuv, including odd heights, strides, alignment, input preservation and fallback widths. Y/UV are byte identical.
- Temporary CPU instrumentation was removed exactly from benchmark.cpp/h; original phone YAML restored, SHA256 f07df4ffa44f118cdc3051d9d50b9d317308b174612e66e3d37ece7ebfe4d5eb.
- camera-colour-final-hashes.json matches all six actual staged/product/phone runtime files. Final source/patch reconstruction passes in WSL. Root RO; SELinux Enforcing.

## Fresh matched measurements

camera-colour-cpu-fresh-comparison.json: old main ISP thread CPU 13664 us/frame, new 11154, 120 samples each (18.4 percent reduction). This excludes RAW worker CPU. Wall 39585 / 32801 us/frame.

Matched 25-second recording gestures: old 519 frames / 23.176800 s = 22.394 FPS, new 566 / 23.276111 s = 24.317 FPS. Both fully decode. Scene-dependent sample, not a guaranteed 30 FPS result. An earlier candidate clip stopped at its file-size limit; it is not used as the matched recording control.

## Final regression

- Four rear 4152x3120 zoom/session photos decode; no fatal exception, wrong-session or double-unlock messages in captured log.
- Front 2552x1920 photo decodes, flash EXIF 0x20, returned rear.
- Final production video: video-colour-final.mp4, 1280x720, 320 frames / 13.262778 s = 24.128 FPS, full video decode passes. No listed camera session/unlock/fatal errors in saved log.
- Fresh current-frame rear photo decodes but remains visibly dim and blurred; it shows a desk/mouse, not detailed text. No successful sharpness calibration claim. Latest video AF chose actuator boundary 511; all-distance AF/noise robustness is still unresolved.
- /data has 236 MiB free after tests. Seven earlier owned test videos were archived, host/device SHA checked and exact MediaStore rows removed; user photos preserved. New test media remain.

Original pending scripts are one-shot guards: do not rerun resume-camera-colour-cpu.py or restore-camera-colour-benchmark.py on the final applied source. Build normally from current source. Keep the full camera goal active: consistently fast 13 MP, continuous/all-distance AF, colour/noise/flash calibration, accurate optics EXIF and sustained 30 FPS are unfinished.
