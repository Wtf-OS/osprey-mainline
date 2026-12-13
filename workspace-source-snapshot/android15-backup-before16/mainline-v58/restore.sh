#!/sbin/sh
set -eu
OUTFD="$2"
ZIP="$3"
ui() { echo "ui_print $*" > /proc/self/fd/$OUTFD; echo ui_print > /proc/self/fd/$OUTFD; }
fail() { ui "ERROR: $*"; exit 1; }
check() { [ "$(sha256sum "$1" | cut -d ' ' -f 1)" = "$2" ] || fail "Checksum mismatch: $1"; }
BOOT=/dev/block/platform/msm_sdcc.1/by-name/boot
[ -b "$BOOT" ] || BOOT=/dev/block/bootdevice/by-name/boot
[ -b "$BOOT" ] || fail 'Boot block device not found'
BOOT_NAME=$(basename "$(readlink -f "$BOOT")")
[ "$BOOT_NAME" = mmcblk0p31 ] || fail 'Unexpected boot partition'
[ "$(cat /sys/class/block/$BOOT_NAME/size)" = 32768 ] || fail 'Unexpected boot partition size'
[ "$(getprop ro.product.device)" = osprey ] || fail 'This ZIP is only for osprey'
WORK=$(mktemp -d /tmp/osprey-mainline.XXXXXX)
trap 'umount "$WORK/system" 2>/dev/null || true; rm -rf "$WORK"' EXIT

ui 'Restoring original boot for this phone'
unzip -o "$ZIP" boot.img -d "$WORK" >/dev/null
check "$WORK/boot.img" 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969
dd if="$WORK/boot.img" of="$BOOT" bs=4096 || fail 'Boot restore failed'
sync
check "$BOOT" 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969
ui 'Original boot restored. Mainline test data remains available.'
