# JPEG storage timing

Six 4152x3120 JPEGs were captured with temporary timestamps around the existing
Storage operations. Each file decoded completely and retained EXIF. The timing
APK changed no storage ordering or validation. Source and installed APK were
restored; the normal APK rebuilt to the exact previous hash
`629e874757a2ca0ca8b1d1b230f20f42dd1e0eaa456411e314194722c55580a2`.

| Operation | Minimum | Median | Maximum |
| --- | ---: | ---: | ---: |
| Open image output | 12 ms | 16.5 ms | 121 ms |
| EXIF/JPEG write | 22 ms | 59.5 ms | 96 ms |
| Close output | 1 ms | 2 ms | 4 ms |
| Publish in MediaStore | 97 ms | 198 ms | 668 ms |

Insert times were 153, 29, 52, 30, 46 and 24 ms. Full save callbacks ranged from
218 to 836 ms. Preview returned in 1255–1439 ms after settled-focus captures;
the first shutter during startup focus took 3269 ms. These operations overlap,
so their durations must not be summed to infer shutter latency.

## Decisions

- ExifOutputStream already wraps its destination in BufferedOutputStream; adding
  another buffer would duplicate an existing mechanism.
- MediaProvider scans a file as part of publishing IS_PENDING=0. The local
  MediaStore API offers QUERY_ARG_DEFER_SCAN, but documents delayed visibility
  and potentially incomplete metadata. Returning from update earlier would not
  prove that the image became usable in the gallery earlier. No deferred scan
  or scan bypass was installed.
- CaptureModule enables the next shutter through onReadyStateChanged. Publishing
  invokes onPictureSaved/notifyNewMedia and does not directly enable the shutter.
  The observed MediaStore tail is therefore separate from the main capture delay.

Raw evidence: `camera-storage-io-phases.log`, `camera-storage-io-phases.json`,
`camera-storage-io-summary.json`. The dark scene is unsuitable for calibrating
shorter lens settling; a lit detail target is still required for that work.
