#!/sbin/sh
set -e
echo 'dc7ed9aacb9961cb8c989a817e7063c460672f8db537abb87c4eaab4c2ff8304  /tmp/lmkd.no-bpf' | sha256sum -c -
grep -q ' /system_root ' /proc/mounts || mount -t ext4 /dev/block/bootdevice/by-name/system /system_root
target=/system_root/system/bin/lmkd
[ -f "$target" ]
[ -w "$target" ]
[ -f /cache/lmkd.before-no-bpf ] || cp -p "$target" /cache/lmkd.before-no-bpf
cp /tmp/lmkd.no-bpf "$target"
chown 0:0 "$target"
chmod 0755 "$target"
chcon u:object_r:lmkd_exec:s0 "$target"
sync
