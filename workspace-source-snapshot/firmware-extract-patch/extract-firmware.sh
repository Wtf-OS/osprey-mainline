#!/sbin/sh
set -eu

system=/system_root
firmware=/firmware
target=$system/system/vendor/firmware

umount "$system" 2>/dev/null || true
umount /system 2>/dev/null || true
umount "$firmware" 2>/dev/null || true
mount -t ext4 -o ro /dev/block/bootdevice/by-name/modem "$firmware"
mount -t ext4 -o rw /dev/block/bootdevice/by-name/system "$system"
mkdir -p "$target"

count=0
for source in "$firmware"/image/*.gz; do
    [ -f "$source" ] || continue
    name=${source##*/}
    name=${name%.gz}
    gzip -dc "$source" > "$target/$name.tmp"
    mv -f "$target/$name.tmp" "$target/$name"
    chmod 644 "$target/$name"
    chcon u:object_r:firmware_file:s0 "$target/$name"
    count=$((count + 1))
done

[ "$count" -gt 0 ]
[ -s "$target/modem.mdt" ]
sync
umount "$system"
umount "$firmware"
echo "Extracted $count firmware files, including modem.mdt"
