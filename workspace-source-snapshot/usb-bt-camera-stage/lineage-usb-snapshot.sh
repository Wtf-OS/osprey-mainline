#!/system/bin/sh
sleep 15
exec > /cache/lineage-usb-snapshot.txt 2>&1
date
echo === properties ===
for k in sys.usb.config sys.usb.state sys.usb.ffs.ready sys.usb.configfs init.svc.adbd ro.adb.secure ro.debuggable persist.sys.usb.config; do echo "$k=$(getprop "$k")"; done
echo === processes ===
ps -A | grep -E "adbd|usb|zygote|system_server"
echo === nodes ===
ls -ld /dev/usb-ffs /dev/usb-ffs/adb /dev/usb-ffs/adb/* /dev/usb-ffs/mtp /dev/usb-ffs/mtp/* /dev/usb-ffs/ptp /dev/usb-ffs/ptp/* /dev/mtp_usb /dev/ptp_usb 2>&1
echo === functionfs-mounts ===
cat /proc/mounts | grep -E "functionfs|/cache"
echo === gadget ===
for k in enable functions idVendor idProduct state; do p=/sys/class/android_usb/android0/$k; echo "$p: $(cat "$p" 2>&1)"; done
echo === adbd-process ===
for p in $(pidof adbd); do echo "PID $p"; cat /proc/$p/status; ls -l /proc/$p/fd; done
echo === adbd-and-usb-logcat ===
logcat -b all -d -v threadtime -s adbd:V init:I UsbDeviceManager:V UsbDeviceManagerJNI:V UsbPortManager:V AdbDebuggingManager:V "*:S" | tail -500
echo === wifi-state ===
getprop init.svc.wcnss-service
ls -l /sys/class/net
echo === usb-dmesg ===
dmesg | grep -i -E "usb|ffs|adb|mtp|functionfs|ci13xxx" | tail -180
echo === wifi-dmesg ===
dmesg | grep -i -E "wcnss|wlan|pronto|wifi" | tail -100
