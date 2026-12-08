# Active USB and Android autosuspend

## Evidence

The phone completed boot and kept the same uptime while USB repeatedly disappeared.
Logs in `usb-flap-kernel.txt` and `usb-flap-logcat.txt` show system suspend/resume,
FunctionFS endpoint shutdown and reconfiguration of ADB/MTP. Keeping Android awake
on USB held transport 147 stable for over a minute; explicit screen sleep dropped
it. Merely enabling `ci_hdrc.0/power/wakeup` did not prevent that; the setting was
returned to its original disabled value.

ChipIdea's `udc_suspend()` disconnects a connected gadget when its USB bus is not
suspended or controller wakeup is disabled. The driver had no wakeup source to
hold off Android autosuspend during an active host connection.

## Change

`fix-usb-active-autosuspend.patch` adds a dedicated `ci_hdrc-usb-active` wakeup
source. A connected port-change event acquires it; USB bus suspend, disconnect,
activity teardown and UDC destruction release/unregister it. Failed UDC startup
also unregisters it. No wakeup hold is acquired merely for synthetic VBUS, because
this board's ID-only extcon reports VBUS even without a physical host.

The kernel compiled successfully. `stage-usb-active-autosuspend.py` verified that
DTB, lk2nd, command line, release and every installed module hash stayed unchanged.
Only Image.gz and the resulting boot changed. Installed boot readback:
`06fff43359cab412d55e28f735f5822ef616c84064f85861175fd3418e837267`.

The normal reboot started kernel build #35. Android completed boot, SELinux stayed
Enforcing, and `ci_hdrc-usb-active` appeared in wakeup class. With
stay_on_while_plugged_in=0 and Android Asleep, both panel/LED bl_power values were 4
while USB remained configured. The host monitor records the transport ID every
five seconds without continuous shell traffic.

## Verification

The screen-off host observation passed: all 20 samples from 16:39:04 through
16:40:40 contained transport 151, with no disconnect. The parsed result is in
`usb-active-autosuspend/idle-monitor-summary.json`; the raw record is next to it.
Android was Asleep, stay-on was false, both backlights were off, and SELinux was
Enforcing. No continuous shell loop was used to keep the USB bus busy.

The user physically unplugged USB for approximately 30 seconds and reconnected
without waking the screen. USB returned automatically as transport 152, Android
remained Asleep with stay-on false, and the full suspend success count increased
from 0 to 1. Thus the new source released while unplugged and did not prevent
the phone from sleeping without a host. The cached wakeup-class counters and UDC
state are recorded in `before-unplug.txt` and `after-replug.txt`.
The post-reconnect observation also passed: all 14 samples from 16:43:28 to
16:44:34 retained transport 152, with no disconnect. The final state still showed
USB configured, adbd running, both backlights off, stay-on=0, original controller
wakeup policy disabled, SELinux Enforcing and the system block read-only.
Results are in `replug-monitor-summary.json` and `final-state.txt`.
The full ROM ZIP has not been repacked. Active host USB intentionally prevents
system suspend while the bus is active; it does not require the display to stay on.
