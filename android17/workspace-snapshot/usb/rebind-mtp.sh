#!/system/bin/sh
set -eu
G=/config/usb_gadget/g1
echo '' > "$G/UDC"
echo 0x4ee2 > "$G/idProduct"
echo "$(getprop sys.usb.controller)" > "$G/UDC"
