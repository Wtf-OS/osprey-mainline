# Installed fixes, 2026-10-03

## Kernel

- Source: `/home/debian/osprey-port/lineage/kernel/motorola/msm8916/mm/vmscan.c`.
- Backported the zone-wide file-cache accounting fix from https://lkml.iu.edu/hypermail/linux/kernel/1407.3/05115.html.
- That change alone did not stop the loop. Added forced scanning at the final kswapd priority and upward rounding for forced fractional scans, preventing small nonempty LRUs from producing zero scan targets.
- Running kernel: `3.10.108-HybridX-S #23 SMP PREEMPT Sat Oct 3 03:37:45 CEST 2026`.
- Installed boot SHA256: `915297bd506278ef402c56733c2e8ffeba797ca0f33fbca7b4a0d22b76aadf64` (`../boot-reclaim-small-lru-20261003.img`). Partition readback matched.
- Original ramdisk and DT were retained. Earlier boot images remain available in the workspace for rollback.
- In the 262.63–282.79s uptime idle sample, kswapd CPU ticks stayed at 3596 and HighMem scan counters did not change. At 352.65s they were still unchanged. Later allocations caused brief reclaim work, followed by sleep. This observation does not prove every workload is fixed.

## Trebuchet

- Source: `/home/debian/osprey-port/lineage/packages/apps/Trebuchet`.
- `DesktopVisibilityController.setRecentsGestureEnd`: only mark launcher paused after a cancelled gesture when desktop tasks are visible. Previously its Activity was resumed but internal resumed flag was absent, causing app launches to wait indefinitely for another resume callback.
- The first rebuilt APK exposed a build-flag mismatch with installed SystemUI: both tried to own the navigation bar, crashing TouchInteractionService with BadTokenException (duplicate window type 2019). Restored the old APK temporarily, then disabled taskbar/navbar unification on phones in FeatureFlags.java to retain SystemUI navigation ownership.
- Final build succeeded in 3:03. Updated launcher installed with `adb install -r`, keeping data and desktop layout.
- Final APK SHA256: `a6ea17e07637fa07132a8ede83ce63635d0ff7dfb5810a4b92b8c538354fabe8` (`TrebuchetQuickStep-fixed.apk`). This replaces the earlier incompatible APK at the same artifact path.
- After three short navigation gestures, launcher retained resumed/deferred-resumed/window-focused flags. No duplicate-navigation crash was observed with the final APK.
- User confirmed app icons open applications after final installation. Synthetic tap attempts were inconclusive, so they are not claimed as successful verification.
- Backup APK: `../reclaim-fix-20261003/TrebuchetQuickStep-before.apk`.

Live logcat and 5-second telemetry run in this folder; PIDs are recorded in `../active-capture.json`. Create `STOP` here to stop the telemetry sampler. Changes remain in the source working trees; unrelated existing changes were preserved.
