# HIDL lookup latency fix — installed 2026-10-03

## Source and build

`system/libhidl/transport/ServiceManagement.cpp`: removed the unconditional one-second sleep and accompanying warning when VINTF enforcement is disabled. Immediate lookups preserve existing transport selection, interface validation, passthrough fallback and notification-based retries for declared hwbinder services. Undeclared legacy services still use the existing best-effort lookup and must be declared in the manifest for reliable startup ordering; the previous fixed delay was only a heuristic.

Built installed system/vendor libhidlbase targets with Ninja -j8 (1163 actions, including stale dependencies). `git diff --check` passed. ABI comparison with phone libraries found no removed exported symbols, no new required strong symbols and unchanged DT_NEEDED libraries. Only the two libhidlbase libraries were installed; other newly built dependencies were not copied.

System SHA-256: cb2b34757e9dc958a0c6fa011b9b9070697d45ab8119cfdd0fcf8007200f1b2b
Vendor SHA-256: 8be1ea357589d0f0781e60e2697d79e98b4628c16e469bf314d8f6a0e246b915

Phone backup: /data/local/tmp/osprey-hidl-backup-20261003. Local originals, fixed libraries, ABI check and source.patch are in this directory. Installation used new files and atomic rename, preserving original SELinux labels. The initial remount-to-read-only returned busy; the normal reboot took unusually long but completed by itself. A proposed forced reboot was rejected by automatic approval review and was NOT executed. New boot confirmed system partition read-only, boot_completed=1, zygote and SurfaceFlinger running.

## Measurements

Three force-stop cold launches of Calculator on an unlocked screen:

| Attempt | TotalTime |
| --- | ---: |
| 1 | 1928 ms |
| 2 | 1546 ms |
| 3 | 1334 ms |

Median: 1546 ms. Previous individual measurements were 4704 ms and 4943 ms. This is a roughly 67% reduction relative to 4704 ms, with warm filesystem caches affecting later cold process launches. No app compilation setting was changed in this round.

Graphics fallback to mapper 2 now finishes in 10–15 ms between the logged unsupported mapper 4/3 results and Gralloc2 initialization, instead of consecutive one-second delays. In the post-boot measurement window, no old lookup-delay warning, excessive-light-delay warning, fatal signal, fatal exception or link failure was found. Lights HAL, Wi-Fi HAL, Bluetooth HAL and camera daemon are running; this checks process availability, not complete functional hardware operation.

## Remaining observations

The full reboot exposed an ART extension error: `Unexpected component count in /system/framework/arm/boot-framework-adservices.art, received 29, expected non-zero and <= 26`. This revises the earlier v3 report: absence in the earlier captured log did not establish acceptance on every boot. No ART files were changed by the HIDL fix. This extension compatibility issue requires separate follow-up; JIT remains disabled and memory pressure still contributes to latency. The saved and current shell BOOTCLASSPATH both contain 40 JARs and match.

A media APEX process still emitted the old HIDL warning during boot because its private copy of libhidlbase was not replaced. Updating the two system/vendor libraries addresses the measured app and LightsService lookup delays without altering an APEX package.

Continuous logcat and performance collection are active in this directory; process IDs are recorded in ../active-capture.json.
