# Wake-flicker video review

Input: PXL_20261011_233705849.mp4, duration 36.06 s.
The recording includes boot animation, entry into keyguard and user interaction.
It shows brightness changes and apparent short image displacement. Some frames
also have camera-motion blur and exposure changes, so the video alone does not
prove a DSI timing fault or hardware damage.

Current hardware-composition state had four DEVICE layers. A reversible live
SurfaceFlinger 1008 i32 1 probe changed all four to CLIENT, composing via GPU
before scanout. The user reported unchanged flicker. Normal composition was
restored with SurfaceFlinger 1008 i32 0.
The display pipeline and DSI still run; this probe isolates hardware overlay
composition, not all display-controller behavior. It is not a permanent fix.
Restore normal composition with SurfaceFlinger 1008 i32 0.

Current kernel log had one INTF1_UNDER_RUN at 79.516575 s. The supplied video
was not recorded synchronously with the current log, so event correlation is
not established. Do not infer current image/package identity from wall dates.
The awake register dump is retained in kms-awake.txt. Pixel clock is
70.284766 MHz, byte clock 52.713574 MHz, MDP 320 MHz, clk-pre/post 0x1a/0x04.
PHY timings are 79 1a 12 00 3e 42 16 1e 15 03 04 00, compared with donor
7b 1a 10 00 3e 42 16 1e 15 03 04 00. These are measurements, not proof of
a timing fault. FIFO 0x44441000 has HS overflow flags, which donor can mask
during video command transfer; do not assume they correlate with flicker.

Donor backlight commands do not request CMD_REQ_HS_MODE, so their default
LP mode is retained. The confirmed shutdown discrepancy is donor reset-off
sequence <1 101>, <0 0>: reset remains deasserted 101 ms after sleep-in.
The panel unprepare now waits 101 ms before asserting reset and dropping
regulators. The rebuilt module and recovery ZIP include this change.
The user reported unchanged flicker and narrowed it to brightness changes.

Next probe: brightness uses an explicit two-byte DCS short-write in HS
through the existing host transfer operation, without mutating the panel's
shared MIPI_DSI_MODE_LPM flag. Initialization and sleep commands remain LP.
This differs from donor LP brightness and is an experimental transport probe,
not a claim that Motorola used HS. Build and package hashes passed; physical
brightness validation is pending.

The user reported unchanged flicker with HS brightness. That probe is reverted
in source and the new package. A private ftrace instance demonstrated actual
clk_set_rate events for dsi0vco_clk 421728000, pixel 70288000 and byte 52716000
following brightness commands. These are not merely clock-rounding requests.
The previous actual VCO was 421708593: PLL rounding makes repeated requests
reprogram it while video is running. xfer_prepare no longer sets link rates;
power_on still sets rates before enabling clocks and transfer rejects an
unpowered host. Clock references during commands remain balanced.
Physical validation of this fix is pending; no claim of resolved flicker yet.

### DSI command PLL retuning fix

The HS brightness probe did not improve physical flicker and was reverted to
normal LP DCS writes. Private clock tracing showed that brightness commands
reprogrammed the 28nm VCO to 421728000 Hz and its pixel/byte descendants while
video was running. The actual recalculated VCO is 421708593 Hz, so rounding
made repeated clock requests execute real set_rate callbacks.

msm_dsi_host_xfer_prepare no longer repeats link_clk_set_rate. Host power-on
still sets link rates and enables clocks; dsi_host_transfer rejects an
unpowered host. Command clock enable/disable references are unchanged.
Both the canonical modules and v5 recovery ZIP include the fix; msm.ko SHA256
is 4be938d9493c90ad2a61acee3ac7c0226bd5ba8e6c15f2c2148d818f3942c4a0.
The installed module hash matches. Android reached boot_completed=1 and
Charging, with no DSI error or MDP underrun in the captured log.

Five isolated brightness changes after reboot produced no DSI/MDSS rate
changes (brightness-clock-fixed-trace.txt). A second trace overlaps the user's
screen-off/on test: clock programming is still visible from the Android
hardware service on screen enable, not from the shell brightness commands.
The user confirmed brightness changes and Power wake no longer flicker or
shift the image. This is a short hardware check, not long-term stress testing.
