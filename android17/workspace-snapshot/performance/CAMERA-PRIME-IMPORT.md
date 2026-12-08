# JPEG CPU buffer import correction

The Android 17 phone uses separate MSM GPU and KMS DRM devices. The custom
`msm_gem_prime_import()` identity check was installed only in the combined
`msm_driver`. The split driver initializers fell back to the generic PRIME
importer, which does not recognize MSM's custom DMA-BUF operations. Importing
an MSM buffer into another process therefore constructed a new object with
`MSM_BO_WC`, losing the original CPU cache attribute.

## Accepted changes

- Install a cached-memory import callback in both split driver initializers.
  It recognizes only same-device MSM DMA-BUFs with `MSM_BO_CACHED`. WC buffers
  and imports from another DRM device retain the generic fallback.
- Allocate cached MSM memory only for linear, one-row R8 CPU-only blobs.
  GPU, camera DMA, rendering and unknown usage flags remain excluded.
- Check both minigbm libraries against the staged product when packaging
  `system.img`, alongside the existing module and Camera2 checks.
- Ignore a video-start click until both the camera device and preview exist.
  Stopping an existing recording remains available. The extracted actual Java
  guard passed all 16 combinations in `check-video-shutter-readiness.py`.

The preliminary two-line change using the unrestricted existing importer was
**rejected** after GPU IOMMU faults appeared. Its results below explain the
diagnosis, not the final GPU policy. The final source patch is
`msm-cpu-blob-import.patch`, and the installed module is
`msm-cached-prime-import.ko` (SHA-256
`606153599d86ecd97ac5e82ea6199619a626310482b022790afbf46fe1ec9d98`).

## Evidence

- `camera-blob-allocation-actual.log`: the real JPEG allocation was already
  cached before the kernel correction; allocation alone did not solve it.
- `camera-copy-cpu-synthetic.log`: in the same application, JPEG copies took
  45–60 ms while a synthetic direct buffer took 5 ms.
- `probe-camera-blob-import.cpp`: starts a fresh importing process with exec,
  registers the exported buffer and verifies every copied byte. A fork that
  directly mmaps the DMA-BUF does not exercise this failing import path.
- `camera-blob-independent-import-before.log`: CPU-only 4 MiB import median
  59,649 us; hardware-camera control 60,337 us.
- `camera-blob-independent-import-after.log`: CPU-only median 3,993 us;
  hardware-camera control 52,603 us. Both paths preserve exact bytes.
- `camera-blob-independent-import-cached-only.log`: final limited callback,
  CPU-only median 3,943 us, hardware-camera control 66,802 us; exact bytes.
- `camera-blob-transfer-allocation-diagnostic.json`: real JPEG copy times
  58, 60, 60 ms before the kernel correction.
- `camera-blob-transfer-prime-import-fixed.json`: copy times 11, 18, 20 ms
  afterward. All three JPEGs decode at 4152×3120 with EXIF.
- `camera-cached-import-video-zoom-snapshot.json`: final module and normal APK;
  real video zoom changes the crop, a snapshot and immediate stop produce a
  decodable 1280×720 JPEG and H.264/AAC movie, 442 video frames over 19.197811
  seconds. This run does not establish 30 FPS recording performance.
- `camera-cached-import-normal-photo.json`: a fresh 4152×3120 JPEG from the
  final normal APK after more than three hours of uptime, fully decoded with EXIF.

Whole capture time has **not** shown a reliable improvement: the last three
preview-return times were 1888, 2161 and 1339 ms. Sensor mode changes, software
ISP, JPEG encoding and preview restoration remain in that total. Do not present
the copy-time reduction as the same reduction in shutter-to-preview latency.

## Runtime and build state

Normal Camera2 was rebuilt and restored after diagnostics, SHA-256
`21748c51ad8203f2ad8e2ad0a25175a3028e3faeb9c037ef85175d0ecba1c35e`.
The phone uses the new MSM module and normal minigbm libraries. SELinux stays
Enforcing and the system root stays read-only. The existing boot image and
kernel configuration were preserved; the module was loaded by ordinary reboot.
On reinspection after over three hours of uptime, the crash buffer was empty
and no GPU IOMMU faults or hangchecks appeared in the kernel log.

`camera-prime-import-product-verification.json` records staged module/library
hashes. A complete `system.img` has **not** been rebuilt with these changes.
The package checks must reject the stale image until it is rebuilt.
