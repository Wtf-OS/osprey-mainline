# Android 17 standby investigation

## Measured baseline

Battery history records screen-off from 12:57:57 to 16:21:52 on October 19.
The fuel gauge charge counter changed from 2132 to 1861 mAh: approximately
271 mAh / 3.40 h = 80 mA. The displayed capacity remained at 97% during sleep
and updated to 85% on wake. BatteryStats attributes this delayed report to the
new screen-on interval; its screen-on/off energy split is not reliable here.
This is a fuel-gauge estimate, not an external current measurement.

BatteryStats records only about 68 seconds of screen-off uptime across over
3 hours of elapsed screen-off time. Kernel log timestamps alone therefore
must not be treated as proof of rapid repeated wakeups.

## Confirmed configuration and exclusions

- CPU is mostly idle. Wi-Fi is disabled. DRM/DSI/GPU, CAMSS/CCI and Venus
  report runtime suspended with the screen off.
- Android suspend is available and has successful cycles. The charger wake
  lock is intentional while USB is connected for thermal-monitor safety;
  it does not explain the earlier unplugged interval.
- Live CPU idle driver is `qcom_spm`, with WFI and standalone power collapse.
  Its `qcom_pm_collapse()` in `drivers/cpuidle/cpuidle-qcom-spm.c` passes
  `QCOM_SCM_CPU_PWR_DOWN_L2_ON`. This path does not power down shared L2.
- `lk2nd/lk2nd/smp/spin-table/spin-table.c` disables PSCI for the stock
  firmware boot path and converts the standalone idle state to the SPM
  compatible. Merely enabling PSCI in the kernel config will not add
  working cluster power collapse to this boot chain.
- The donor 3.10 `msm8916-pm.dtsi` and `lpm-levels.c` additionally implement
  L2 GDHS/power collapse and RPM sleep notification. Those are absent from
  the active mainline SPM idle path. The custom mainline L2 SAW descriptor
  is explicitly voltage-only.
- The boot command line still contains `clk_ignore_unused`,
  `pd_ignore_unused` and `regulator_ignore_unused`. These suppress initial
  unused-resource cleanup. Their individual standby cost is unmeasured;
  do not remove them all and claim a diagnosed root cause.
- CPU voltage setup holds an MX active-only super-turbo vote. In the RPM
  driver, an active-only vote normally contributes zero sleep voltage.
  However, `rpmpd_aggregate_corner()` clamps both active and sleep votes
  to the maximum until `rpmpd_sync_state()` has run. Check the live provider
  `state_synced` before blaming or changing the CPU voltage plan.
- Modem/audio DSP and WCNSS remain running. This alone does not establish
  whether their firmware has entered its internal low-power state.

## Reconnect measurement and RPM result

Screen-off baseline: October 19, 16:35:17.360, charge counter 1948 mAh.
Reconnect: 16:41:15.432, counter 1940 mAh. Eight mAh over 358 seconds is
approximately 80 mA, reproducing the longer baseline. The two added successful
suspend cycles match a long sleep, one alarm wake, and the USB reconnect.

The live RPM power-controller `state_synced` is **1**. GCC and all three
interconnect providers also report 1. The uncompleted-RPM-sync hypothesis is
therefore excluded for this measured interval. Read-only debugfs genpd summary
confirms MX_AO is on at performance level 6, while ordinary MX/CX and GPU,
CAMSS/JPEG/Venus domains are off. The display was awake on USB for that summary.
Debugfs was unmounted after the read. No clock-register reads were performed.

## Radio comparison and USB wake limitation

At 16:44:23, temporarily enabled airplane mode (previous setting 0).
Radio log confirms RADIO_POWER completed successfully and unsolicited state
changed to OFF. This uses the existing HAL's AT+CFUN=4 implementation, not just
a UI flag. Screen-off baseline 16:45:15.962 is 1950 mAh; the next USB report
at 16:58:04.990 is 1932 mAh: approximately 84 mA over 769 seconds. This does
not show an improvement over the approximately 80 mA control. It is not a clean
isolated RF power measurement: there were many extra wakes, and the user
reports USB became visible only after manually waking the phone. The actual
cable insertion time therefore cannot be inferred reliably from Android's
delayed plugged event. Preserve that limitation in any conclusion.

Restored airplane mode to 0 after collecting the result, confirmed via settings.
No voltages, modules, boot flags or kernel binaries were changed.

The FAN5404x monitor polls every five seconds while awake. Its suspend callback
cancels polling, disables charging for thermal safety, and its resume callback
restarts polling. Neither its device-tree node nor its probe configures a
charger interrupt handler. This explains why charger detection depends on
another successful system wake; USB/VBUS wake routing must be checked before
claiming charging/USB works from standby. Do not fix this by removing the
thermal safety logic or preventing all suspend.

Do not read clock/MMIO registers: an earlier such diagnostic froze this phone.
Do not remove the charger thermal-monitor wake lock to improve measurements.
