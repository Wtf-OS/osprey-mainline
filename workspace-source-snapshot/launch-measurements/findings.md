# Calculator launch profile

Cold launch before changes: 5745 ms; first traced launch: 5846 ms.
After compiling Calculator with `cmd package compile -m speed -f`: 6203 ms, then 5639 ms in the second trace. No clear improvement. Compilation was reverted to `verify`.

The first profile captured 3970 samples with none lost. Filtering Calculator's process showed interpreter and ART resolution functions at the top: `nterp_helper`, `NterpGetMethod`, and `ResolveFieldWithAccessChecks`. Scheduler analysis found about 3.03 seconds of main-thread CPU across the captured interval. The trace includes post-launch idle time; sleep totals are not launch-only latency. Android UI slice markers were unavailable, so the scheduler trace does not identify a specific Java call as the cause.

## Confirmed blockers

1. JIT is disabled in the current ROM. Enabling it for a controlled test and restarting zygote caused system_server to abort: `Could not create private region after zygote fork: Failed to initialize dual view JIT. memfd_create() error: Function not implemented`. JIT was restored to false, system UI returned, and Calculator launched successfully. This kernel needs memfd support before normal dual-view JIT can work.
2. Zygote rejects `/system/framework/boot.art`: `ValidateOatFile found read barrier state mismatch (oat file: false, runtime: true)`. Build artifact `out/soong/dexpreopt/kernel_version_for_uffd_gc.txt` contains `<unknown-kernel>` and `uffd_gc_flag.txt` selects `--runtime-arg -Xgc:CMC`. On this kernel, ART falls back to concurrent copying with read barriers. The precompiled image and runtime do not match.

## Source correction installed

`device/motorola/osprey/lineage_osprey.mk`: set `PRODUCT_ENABLE_UFFD_GC := false`. This explicitly selects compatible precompilation for a kernel without userfaultfd. Final v3 ART images were rebuilt against the phone matching JARs and installed through TWRP. The phone booted with the property false and without the image mismatch in its v3 log. Cold Calculator launch measured 5086 ms with verify and 4704 ms after speed compilation, which remains installed. These are individual measurements, not benchmark medians. See rebuild-result.md for package hashes and limitations.

No RWX fallback or executable-memory security relaxation was added. The test did not change the persistent JIT setting. Live log capture was resumed after ADB root. Raw profiles, traces and snapshots are in this directory.

