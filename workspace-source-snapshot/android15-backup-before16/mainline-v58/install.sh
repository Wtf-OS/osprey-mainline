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

ui 'Mainline v58: preparing existing osprey installation'
unzip -o "$ZIP" boot.img runtime.tar -d "$WORK" >/dev/null
check "$WORK/boot.img" 3297fba7ae4028de475724fedae37bd584b51edf1755da5ea712264662b5c129
check "$WORK/runtime.tar" 84cbd6dc0b01fb4e312128b26111bf1fa88af5a7020bb655a776f63fb1dbc765
mount /data 2>/dev/null || true
DATA=/data/mainline-probe-data
[ -d "$DATA" ] && [ ! -L "$DATA" ] || fail 'Existing mainline test data missing; mount/decrypt Data first'
grep -qx osprey-mainline-test-data-v1 "$DATA/.mainline-probe" || fail 'Mainline data marker missing'
mkdir "$WORK/system"
SYSTEM=/dev/block/platform/msm_sdcc.1/by-name/system
[ -b "$SYSTEM" ] || SYSTEM=/dev/block/bootdevice/by-name/system
[ "$(basename "$(readlink -f "$SYSTEM")")" = mmcblk0p41 ] || fail 'Unexpected system partition'
mount -t ext4 -o ro,noload "$SYSTEM" "$WORK/system" || fail 'Cannot read installed system'
check "$WORK/system/system/build.prop" 9e9c47615d42c2563da9fd564921352c59570d7248fa288d596cdcb853584920
check "$WORK/system/system/vendor/etc/selinux/precompiled_sepolicy" 04b55673274a5c68e0d84a15d7dd04d21596567efb9c0902a619c97c8beb15a2
umount "$WORK/system"
CURRENT=$(sha256sum "$BOOT" | cut -d ' ' -f 1)
[ "$CURRENT" = 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969 ] || [ "$CURRENT" = 3297fba7ae4028de475724fedae37bd584b51edf1755da5ea712264662b5c129 ] || [ "$CURRENT" = 3501e2b02a3f1b6abf60281408a593ec1dee53de041c9bf3e9a9be04be75d44a ] || fail 'Boot changed since package preparation; refusing to overwrite'
BACKUP=/data/media/0/mainline-backup
mkdir -p "$BACKUP"
if [ ! -f "$BACKUP/pre-mainline-boot.img" ]; then
    [ "$CURRENT" = 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969 ] || fail 'Original boot backup missing'
    dd if="$BOOT" of="$BACKUP/pre-mainline-boot.img" bs=4096 || fail 'Boot backup failed'
fi
check "$BACKUP/pre-mainline-boot.img" 0c5c3016c9dc35668486a08bdccefe884dd6eeb6ee247a14e776476251eb9969
ui 'Original boot backup saved; installing mainline runtime'
mkdir "$WORK/runtime"
tar -xf "$WORK/runtime.tar" -C "$WORK/runtime"
# Reject symlink destinations before copying into the separate test directory.
for name in graphics-libs graphics-bin mesa-libs networkstack-runtime wifi-runtime wifi-runtime/product-overlay strict-runtime camera-runtime camera-runtime/lib camera-runtime/lib/libcamera camera-runtime/lib/libcamera/ipa camera-runtime/libexec camera-runtime/libexec/libcamera camera-runtime/share camera-runtime/share/libcamera camera-runtime/share/libcamera/ipa camera-runtime/share/libcamera/ipa/soft camera-runtime/bin; do
    [ ! -L "$DATA/$name" ] || fail "Symlink destination: $name"
done
find "$WORK/runtime" -type f | while read file; do
    relative=${file#"$WORK/runtime/"}
    target="$DATA/$relative"
    [ ! -L "$target" ] || exit 1
    mkdir -p "$(dirname "$target")"
    cp "$file" "$target.mainline-new"
    chmod 0755 "$target.mainline-new"
    mv -f "$target.mainline-new" "$target"
done || fail 'Runtime copy failed'
sync
ui 'Writing boot (lk2nd + compact Android image)'
dd if="$WORK/boot.img" of="$BOOT" bs=4096 || fail 'Boot write failed; restore with rollback ZIP'
sync
check "$BOOT" 3297fba7ae4028de475724fedae37bd584b51edf1755da5ea712264662b5c129
ui 'Installed. Recovery and system were preserved. Reboot System to start mainline.'
