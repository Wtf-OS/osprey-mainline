# Backlight and persistent wall time

## Observed faults

With Android asleep (`mWakefulness=Asleep`, DCS backlight `bl_power=4`),
the independent ROHM BD65B60 at I2C 0, address 0x64 still had PON=1,
ILED=255 and CTRLSET=0x26. Mainline controlled the panel's DCS PWM but
had no driver for this LED power stage. Motorola's 3.10 driver explicitly
clears register 0x0e on brightness zero, because ILED=0 alone still passes
1/256 of the maximum current.

Writing PON=0 with the display already asleep removed the physical glow,
confirmed by the user. The short USB-charging comparison is saved in
`backlight-current.json`; its noisy instantaneous currents are not a verified
unplugged standby improvement. The original PON value was restored after
the comparison.

The system clock was ticking but several hours wrong. RTC still reports
1970; Android's attempt to store a corrected time returns ENODEV because
the PM8916 driver has neither write permission nor an offset NVMEM cell.
No network time suggestion had arrived. Motorola also prohibited direct
RTC writes; keep its raw counter intact for firmware compatibility.

## Source changes

* Add BD65B60 as a backlight device on its known board address. Keep existing
  current/OVP programming and panel PWM brightness, but gate the LED output
  through panel enable/disable and driver shutdown.
* Load its module before MSM DRM and add the DT backlight phandle. Retain
  the existing DSI clock fixes and panel regulator/reset sequence.
* Integrate upstream LineageOS TimeKeep, pinned at
  `07f619c12dd80052f865c51e5d8c77d860c68c64`, with its original SELinux domains.
  Label only the actual PM8916 RTC subtree as sysfs_rtc. TimeKeep stores a
  persistent wall-time offset and restores it against the battery-backed raw
  counter; it does not rewrite PMIC time.
  Its app-domain selector is corrected to `user=_app`: the upstream manifest
  does not declare a shared system UID. No system UID is granted to the app.
  Native ATS data uses its own `vendor_timekeep_data_file` label; the receiver
  only updates its property and has no vendor data-file write grant.

Source integration: `fix-backlight-timekeep.py` (one-shot, asserts its inputs).
Build: `build-backlight-timekeep.sh`, using the checkout's existing
SOONG_BUILD_MEMORY_LIMIT_BYTES control at 16 GiB. The initial unlimited
Soong invocation ended with SIGHUP after heavy memory/swap pressure.

The bounded full analysis was later cancelled after continued memory pressure.
`compile-timekeep-scoped.py` now reuses `timekeep-recipes.json` and the existing
Android Clang/JDK/sysprop/aapt2/d8/signapk/checkpolicy/version_policy/secilc tools.
It builds the original sources, checks the APK certificate against Settings,
compiles the final policy without disabling neverallow, and checks seapp rules.
Its completed outputs are recorded in `~/osprey-port/timekeep-scoped/built.json`.
The invalid interrupted primary Ninja graph was removed so the next normal
`m` regenerates it; object files, compiler cache and logs were preserved.

The complete staged manifest is `backlight-timekeep/manifest.json` (15 paths).
Backlight-only installation was read back successfully; its boot SHA256 is
`957e17d806bff9b730c011c92bd840bb816d8b1d3cd079fda62c65874f578748`.
ADB later returned: uptime was 76071 seconds, boot completed, with only the old
DCS backlight class present. This proved the new driver had not booted yet.
USB disappeared around suspend/resume; keeping the phone awake on USB allowed
the complete 15-path installation to finish, with every hash read back and
SELinux Enforcing. The receipt is `backlight-timekeep/installed-manifest.json`.
A normal `adb reboot` then succeeded. Post-reboot runtime validation is pending.
Temporary `stay_on_while_plugged_in=2` must be restored to its original value 0
after verification; it was used only to keep the installation link available.
Source-owned boot/modules now match the verified backlight installation receipt.

## Rejected first boot and rollback (2026-10-20)

The user reported stripes, flicker and a vignette persisting into TWRP, then
clearing after a prolonged full power-off. Do not reinstall the original stage:
`backlight-timekeep/REJECTED.txt` blocks its installer.

Recovered evidence is in `backlight-failure-logd/`; pstore contained only an empty
annotation, not the failed kernel console. The current log repeatedly reports
`Cannot read panel brightness range: No such file or directory` from the Lights
HAL. Watchdog then kills system_server while its main thread waits for ILights.
This proves that panel/backlight initialization failed, not which kernel probe
failed. The early kernel failure and the electrical cause of the physical stripes
were not retained. Do not claim permanent panel damage or a proven voltage fault.

The new panel driver required the LED class before it could finish probing. The
LED probe in turn performed I2C operations immediately, before panel prepare.
Mainline's `regulator-panel-vddio` and Motorola's `backlight-reset` both control
GPIO36. This exposes a power/probe ordering dependency; without the early kernel
console it remains a likely explanation, not proof of a failed I2C transaction.
The existing `regulator-boot-on` and `regulator_ignore_unused` also mean that a
powered-off LED during probe cannot simply be assumed.

TimeKeep independently logged `Time restored!` at 14:23:13.002, in
`osprey-boot.log.1:31629`. Its integration remains installed; full clock persistence
and receiver validation still require a healthy Android boot.

The panel source was restored to its preceding HEAD (preserving the established
8-bit DCS/DSI fixes), the DT backlight dependency and hardware-script load removed,
and the module rebuilt. The regenerated DTB exactly matches the one embedded in
the prior boot image. In TWRP, restored and read back:

* boot: `e200fb142263705b31e32c42f39020a786528e810028a45657302dfe1fc49d79`
* panel module: `6c474ec6dfd8ce8a27534c0def48e4d466e423f66e6a0dcca3ef69dad0c7ca01`
* hardware script: `9877d425d42f5a0bada493836fe61241a85f4ae71d23fc2ffac476d902a7cafa`

SELinux file labels were retained, system unmounted and block marked read-only.
Canonical boot/module metadata and product outputs now match the rollback.
The phone was deliberately left in recovery; no post-rollback Android boot has
been attempted. This rollback withdraws the backlight fix; the original screen-off
glow remains unresolved. Any replacement must avoid probe-time I2C access before
its power supplier is guaranteed, and preserve display handoff and shutdown order.

## Confirmed startup omission and sequenced replacement

Further inspection corrected the initial hypothesis: actual hardware initialization
is the explicit module list in `/init.osprey.rc`, not `osprey-hardware.sh`.
The failed package changed only the latter. The actual init loaded the panel and
MSM without ever loading bd65b60, while the panel required that supplier. This
explains the absent panel backlight and the LightsService watchdog loop. The
electrical mechanism behind the transient physical stripes remains unproven.

After rollback, Android completed boot, local root ADB returned, and the user
confirmed normal colours and touch. Clock restore worked. A 30-second diagnostic
time change updated persist.vendor.timeadjust from 1790351339 to 1790351368;
restoring PC time returned it to 1790351338. The receiver ran as
`u:r:vendor_timekeep_app:s0:c512,c768`, and native TimeKeep logged that it stored
the adjustment. SELinux remained Enforcing. Temporary USB stay-awake was reset to
0 after that check (enabled again only for the replacement installation).

The replacement stage is `backlight-sequenced/`. Its LED probe performs no I2C
transactions, and its real init explicitly loads bd65b60 before the panel and
simple-framebuffer handoff. The fallback helper matches that order. The generated
init is included in the installed manifest, and the installer verifies that its
only change is the reviewed module-loading line. A live registration check on the
restored Android bound the driver and created its backlight class without changing
PON from 1. The original rejected stage stays blocked.

The replacement installed and read back successfully, including `/init.osprey.rc`.
It then completed boot with both backlight classes, the Lights AIDL service found,
and SELinux Enforcing. Date/time survived the restart. The first automated cycle
(`backlight-sequenced/off-on-cycle1.txt`) recorded:

* Asleep: panel bl_power=4, LED bl_power=4, physical PON register=0x00.
* Awake: panel bl_power=0, LED bl_power=0, physical PON register=0x01.

Temporary USB stay-awake was returned to 0. The installed replacement is recorded
in `backlight-sequenced/installed-backlight-only.json`; runtime boot and kernel
logs are next to it. Canonical boot/modules, source init, fallback helper and
product output were updated together using `promote-backlight-sequenced.py`.
The existing ROM ZIP has not been repacked. The user subsequently confirmed that
the glow disappears completely and the correct image returns without stripes.

A second complete automated off/on cycle also recorded panel/LED bl_power 4/4
and PON=0x00 when asleep, followed by 0/0 and PON=0x01 when awake. A third cycle
lost USB during its off-state reads and is explicitly NOT counted as passed;
the two completed cycles are in `off-on-cycle1.txt` and `off-on-cycles2-3.txt`.
USB disappearance on sleep remains a separate unresolved issue.

## Completion requirements

Completed for the installed development system:

* Matched boot/DTB, modules, actual init and TimeKeep/policy installed and read back.
* Android completed boot, Lights HAL available, SELinux Enforcing.
* Two complete hardware off/on cycles cleared/restored PON; physical darkness and
  correct image on wake confirmed by the user.
* TimeKeep's `Time restored!` proves successful settimeofday from raw RTC plus
  persistent offset (the implementation logs this only on success), independent
  of NTP. Correct wall time survived subsequent Android boots. A controlled time
  change verified the app receiver updates the offset in its own SELinux domain;
  PC time was restored immediately afterwards.
* Temporary USB stay-awake restored to 0. Canonical and product init hashes are
  both a16fe68a270b0bf19392a1707c94f290299829b1f23cb8ac2e3e8685a13582d5.

No long-duration battery measurement was performed. The earlier full ROM ZIP is
unchanged and would revert these fixes if flashed; repack it separately.
