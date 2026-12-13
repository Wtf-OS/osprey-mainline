# Cgroup kernel fix installed

- Kernel source: `/home/debian/osprey-port/lineage/kernel/motorola/msm8916`.
- Changed only `kernel/cpuset.c` and `block/blk-cgroup.c` in this pass: allow CAP_SYS_NICE for cross-UID scheduling, retaining existing root/same-UID checks and cpuset CAP_SYS_ADMIN behavior.
- Existing unrelated working-tree changes were retained during the build.
- Build succeeded with the existing GCC 4.9 configuration. Running kernel: `3.10.108-HybridX-S #21 SMP PREEMPT Sat Oct 3 03:13:58 CEST 2026`.
- Active boot partition backed up as `../boot-before-cgroup-20261003.img`, SHA256 `acbd70243735c3ee4ca1f7648f25936a76472b13744cb1f33014ac4876f61198`.
- Installed image: `../boot-cgroup-fix-20261003.img`, SHA256 `28a9a741c2c6eeadf2bb96e9077d1dcfb7d9daeaad9a7a38975b9511b93c3436`. Partition hash matched after write.
- Repacked the original boot image, preserving ramdisk, DT and header fields except kernel length and image digest.
- Android reached `sys.boot_completed=1`. USB ADB worked after reboot.
- Calculator after HOME: cpuset/background, cpu/background, blkio/background. No AddTidToCgroup errors were present in the log read immediately after this app-switch sequence.
- Boot logs had isolated AddTidToCgroup EINVAL errors; these are distinct from the previous EACCES issue.
- Responsiveness is still poor: calculator HOT TotalTime=1802ms; Settings WARM TotalTime=8071ms. These are individual observations, not comparable controlled before/after benchmarks.
- Live logcat and 5-second performance capture remain running in this directory; process IDs are recorded in `../active-capture.json`. Create `STOP` here to stop the performance sampler.
