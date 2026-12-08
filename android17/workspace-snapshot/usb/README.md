# Mainline USB

The device declares `android.hardware.usb.host` so SystemServer starts UsbService.
The framework creates UsbDeviceManager for ConfigFS as well as the old android_usb
driver. The device overlay enables the existing UDC sysfs state monitor.

`osprey-hardware.sh` creates and mounts FunctionFS instances for ADB, MTP and PTP
before system_server opens their control endpoints. MTP/PTP use owner system and
group mtp. The system/core init rules connect `ffs.mtp` and `ffs.ptp`, rather than
the downstream kernel's `mtp.gs0` and `ptp.gs1` functions.

Keep ADB available while testing MTP. The first attempt failed because the
framework still checked only `/sys/class/android_usb`; the saved boot logs
confirmed that no MTP descriptors were written and gadget binding failed.

Accessory, MIDI and USB tethering have not been ported by this change.

The board uses Google's normal Android product IDs for ADB, MTP and PTP.
The recovery ID 18d1:d001 bound Windows to a recovery-only ADB driver; 18d1:4ee2
correctly enumerates separate WPD/MTP and composite ADB interfaces. Both interfaces
were verified after reboot; PTP also reached the configured state.
