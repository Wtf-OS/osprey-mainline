# Osprey: lag capture, 2026-10-03

Capture begins at 00:55:14 UTC (02:55:14 Europe/Warsaw).
Files: logcat.log (ongoing), logcat-snapshot.log, performance.log (5s samples), gfx-cpu-thermal.txt.

- CPU occupied 96–99% across the samples ending 02:55:56 and 02:56:01. Kswapd loop count barely increased during those samples; this particular CPU spike cannot be attributed solely to kswapd.
- Aurora Store (PID 3155) repeatedly missed frames and performed GC. Examples: 497 skipped frames at 02:55:45; 1881ms frame at 02:56:07. GC total time is concurrent work, not equivalent to a stop-the-world pause.
- Calculator launch took 6523ms at 02:56:18. A frame reported 5714ms total and approximately 3244ms waiting for a buffer at 02:56:20.
- Across the first approximately 3 minutes, pswpout rose by 38729 pages (about 151MiB) and pswpin by 20602 pages (about 80MiB), using 4KiB pages. This is cumulative traffic, not additional physical RAM usage.
- Kswapd rapid watermark loop count rose from 81819 to 83331 during activity, then stopped increasing while idle. Short bursts remain despite swappiness=60.
- Graphics counters since process start: SystemUI 712/1040 janky frames (68.46%); Launcher 134/634 (21.14%). These counts cover more than the capture interval. Old GPU timing sentinel values must not be treated as reliable measured GPU durations.
- No ANR or fatal Java crash matched the inspected capture interval.
- Repeated libprocessgroup errors: AddTidToCgroup returns Permission denied when changing application groups. Source cpuset_allow_attach requires CAP_SYS_ADMIN, while current system_server CapEff=0000001806897c20 has CAP_SYS_NICE and lacks CAP_SYS_ADMIN. This is a concrete compatibility candidate; logs alone do not identify the rejected controller for every write.
- Audio format conversion warnings and EGL_BAD_ATTRIBUTE repeat. They warrant separate tracing but are not by themselves proof of the lag cause.

Next priority: trace rejected cgroup writes to the profile/controller, align cpuset authorization with Android scheduling semantics, then measure app switching again. Avoid applying unrelated tuning simultaneously.
