# Osprey CPU bin and DVFS

## Confirmed on this phone

Read from the corrected QFPROM window on mainline, with the donor clock
driver's `get_speed_bin_b()` decoding:

- CPU speed bin: **2**.
- Clock table version: **1**.
- The separate CPR voltage PVS version is **0**, as recorded by the donor kernel.
- Current OPPs: 200, 400, 800, 998.4 and **1209.6 MHz**.
- PM8916 S2: range 0, selector `0x3e` = **1,150,000 uV**.
- Mainline boots with the diagnostic kernel and matching modules. The shared
  L2 SAW regulator is connected to cpufreq. See `cpu-voltage-transitions.txt`
  and `cpu-diagnostic-receipt.json`.

`CONFIG_NVMEM_SYSFS=y` exposes the existing QFPROM driver. The MSM8916 DT supplies
only the corrected region, so this instance has no write callback. The helper
reads only the two clock-binning words, without dumping unrelated fuse data.

## Installed SAW voltage control

`drivers/soc/qcom/spm.c` now provides a voltage-only MSM8916 L2 SAW descriptor.
It preserves PSCI sleep sequences and uses the donor register layout, including
reset at **0x18**, VCTL at 0x1c, PMIC status at 0x14 and PMIC_DATA_3 at 0x4c.
The operation checks PMIC-arbiter presence, refuses hardware AVS and propagates
voltage-command timeouts to cpufreq. DT uses a `power-manager` parent and a
`regulator` child so the regulator is registered against the supply phandle.

Measured on the phone, including independent reads of the S2 PMIC registers:

| CPU frequency | Reported voltage | S2 selector |
| --- | --- | --- |
| 200 MHz | 1,150,000 uV | 0x3e |
| 998.4 MHz | 1,162,500 uV | 0x3f |
| 200 MHz again | 1,150,000 uV | 0x3e |

The helper restores `schedutil` after the measurement. No deferred devices,
SAW timeout, kernel Oops or Java crash was reported by the final checks.
This is a short functional measurement, not a long-term stability assessment.
The 12.5 mV increase at the existing top OPP is a diagnostic step, not a
performance improvement. Suspend voltage restoration has not been measured.

The source changes are saved in `cpu-saw-regulator.patch`; they are also present
in the WSL kernel checkout. The table above records the earlier diagnostic
kernel, before enabling higher clocks.

## Installed 1209.6 MHz experiment

Boot SHA256: `39ebdd53ea65982f4cfc25d6a75ca73c790cf39bf17f92db50872ffcfb2a7525`.
The phone boots Android 17 with matching modules and reports boot completed.

The open-loop plan uses 1.15 V at 200/400/800 MHz and **1.25 V at
998.4/1209.6 MHz**. Measured CPU frequencies and independent S2 PMIC reads
confirm both high clocks, selector `0x46`, and return to 200 MHz / `0x3e`.

L1 memory ACC at `0x01946000` changes only its low nine bits: `0x100` below
the high voltage corner, `0x101` at the high corner. The donor's raw fuse
row 0 bit 52 is clear on this phone, so the alternate `0x100` high map is
not selected. Lower ACC is applied before lowering voltage; higher ACC is
applied after the voltage command succeeds, matching donor CPR sequencing.

The SAW device attaches to the existing RPM **MX active-only** power domain.
Its required OPP is super turbo (mainline level 6 equals donor corner 7;
the donor regulator subtracts its `NONE=1` enum offset before sending RPM).
The live genpd summary confirms `mx_ao=6` and the SAW device vote at 6.
This first experiment holds that active vote even at lower CPU clocks;
dynamic MX voting remains to be implemented. The active-only vote does not
request the high corner in RPM's sleep state.

`measure-cpu-clocks.sh` restores the original governor, checks frequency and
voltage transitions, validates repeated SHA256 output, and times CPU0 using
`/proc/uptime` because the phone's wall clock can be adjusted. Results are in
`cpu-clock-measurements.txt`. Kernel/genpd diagnostics are in
`cpu-clocks-after-kernel.txt`.

Two measurements of 80 MiB SHA256 pinned to CPU0 took **2190/2200 ms** at
998.4 MHz and **1830/1830 ms** at 1209.6 MHz: about 17% less elapsed time
(20% more throughput). CPU temperature was 44–45 C. This short calculation
does not establish application launch speed or long-term stability.

After a screen-off/on cycle, boot remained completed, `schedutil` was restored,
and CPU operation at 1209.6 MHz / 1.25 V continued. No SAW timeout, Oops or
panic appeared in the captured kernel log. This USB-connected cycle did not
record a real PM suspend entry, so it does not validate deep-suspend restoration.

Rollback of the preceding known-working kernel and matching modules is saved
as `boot-clocks-rollback.img` and `modules-clocks-rollback.tar`.

## Limits

The donor `qcom,speed2-bin-v1` table reaches 1,363.2 MHz. This is evidence of a
clock plan, not confirmation that every frequency is stable on mainline or that
1,363.2 MHz is the factory operating frequency.

The donor CPR log records a high-corner open-loop voltage of 1,250,000 uV,
with a 1,300,000 uV ceiling. Do not derive higher-frequency voltage requirements
from the short 1.15/1.1625 V measurement.

Memory ACC and VDD_MX dependencies are included. Voltage restoration across
deep suspend and long-term thermal/battery behavior still need measurement.
A generic PM8916 regulator node would
register every rail and conflict with RPM-managed regulators; do not use it
as a shortcut for S2.

This voltage plan is an experiment for this verified speed-bin-2 phone;
it is not a bin-aware CPR replacement and does not enable 1363.2 MHz.
