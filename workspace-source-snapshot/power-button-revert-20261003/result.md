# Revert power-button workaround

Source commit: 0401df96ae5b6ffd8c2c95811620a92c4121dcf9, reverting 420e49592af89ee04454826e21fc6c13f7295e9b.
PhoneWindowManager.java now matches the pre-workaround version: stock long-press timeout restored, stale-wakeup event reinterpretation and debug logs removed. Other framework bring-up patches and HIDL lookup fix retained.

services.jar rebuilt successfully (812 Ninja actions). Previous installed JAR matched the source build output before rebuilding. New ZIP/DEX archive validation passed; old diagnostic marker exists in the backup and is absent in the rebuilt JAR.

Installed services.jar SHA-256: 8a96899b6768ef12fea5eb209c6b8ed85819bc51272afefffe3c56d9c8eb16b3.
Previous SHA-256: 5f68e32295d018a377be7124848232f502aded520a90f09f001b724a1c1c7ea0.

Atomic replacement preserved root ownership, mode 0644 and system_file SELinux label. Backup on phone: /data/local/tmp/osprey-power-button-backup-20261003/services-before.jar; local copy services-before.jar. Only services.jar was replaced. HIDL system/vendor hashes remain unchanged. Existing precompiled services artifacts were not copied from a different boot classpath; ART performs its normal stale-code validation after the JAR change.

Normal reboot requested after sync. Initial remount read-only returned busy; reboot should restore the normal read-only system mount. No forced reboot was attempted in this round.

Confirmed after reboot: new kernel boot ID, sys.boot_completed=1 at approximately 60 seconds, system partition mounted read-only, services.jar matches installed SHA, both HIDL hashes unchanged. No fatal exception/signal/link failure found in saved boot log. Continuous collectors restarted; active-capture.json points to this directory. Physical button gestures were not simulated.
