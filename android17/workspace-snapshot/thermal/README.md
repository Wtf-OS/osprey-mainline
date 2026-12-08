# Osprey mainline Android 17 thermal reporting

The device uses the existing configurable Pixel AIDL Thermal HAL (version 3),
not the AOSP example with hard-coded temperatures.

Canonical configuration: device/motorola/msm8916-common/configs/thermal-osprey.json.
Integration: mainline.mk, mainline-boot/init.osprey.rc, sepolicy_tmp/file_contexts.

All seven mainline zones are reported by their kernel type names. Values are
converted from millidegrees to Celsius. Monitoring polls every 5 seconds, or
2 seconds above a configured threshold. No userspace cooling devices or power
hints are configured; kernel step_wise cooling and charging monitor stay active.
No SKIN temperature is invented: there is no calibrated enclosure sensor.

CPU passive threshold 75 C comes from mainline msm8916.dtsi; severe 85 C and
shutdown 97 C come from the existing osprey thermal-engine.conf. GPU thresholds
75/95 C match mainline DTS. Battery 44 C is a LIGHT reporting threshold from
thermal-engine.conf, not a new charge-control or shutdown policy.

## Performance snapshot before deployment

Calculator force-stopped launches before AOT: 2861, 2780, 2611 ms.
After cmd package compile -m speed: 2421, 2939, 2086 ms.
The distributions overlap: do not claim a proven speedup. A warm task switch
was 208 ms. The product now requests AOT with PRODUCT_DEXPREOPT_SPEED_APPS +=
ExactCalculator, avoiding the observed prebuilt verify-only state.

The current CPU OPP table ends at 998.4 MHz. Donor trees contain different speed
bins, including one that also ends there. No clock increase was applied without
identifying the bin and a supported voltage/CPR configuration.
## Hardware result

Build succeeded (12m41s including build-graph regeneration). Installed on the
current Android 17 system and verified after a normal reboot. ThermalManager
reports HAL Ready: true, AIDL 3 connected, and all seven temperatures. The service
uses about 3-4 MiB resident memory and 0.2% of one CPU in the sampled cpuinfo
window. The lit idle desktop used about 6% of all four cores. No ANR or crash
was recorded after this reboot. CPU kernel trips remain 75/110 C and step_wise.

No claim of improved launcher frame rate: only the thermal reporting gap and
calculator AOT configuration were changed. Boot-time memory pressure remains
visible on this 1 GB device; calibrated skin/headroom support is still absent.
