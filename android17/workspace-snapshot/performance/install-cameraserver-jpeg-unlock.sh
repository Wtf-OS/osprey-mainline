#!/system/bin/sh
set -eu
[ "$#" -eq 2 ]
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
file_sha() { sha256sum "$1" | cut -d ' ' -f 1; }
payload=/data/local/tmp/cameraserver-jpeg-unlock
target=/system/bin/cameraserver
[ "$(file_sha "$target")" = "$1" ]
[ "$(file_sha "$payload")" = "$2" ]
backup=/data/local/tmp/cameraserver-before-jpeg-unlock
if [ ! -f "$backup" ]; then
    cp -p "$target" "$backup"
fi
[ "$(file_sha "$backup")" = "$1" ]
stopped=0
finish() {
    sync
    mount -o remount,ro /
    if [ "$stopped" -eq 1 ]; then start cameraserver; fi
}
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap finish EXIT
cp "$payload" "$target.new"
chmod 0755 "$target.new"
chown 0:2000 "$target.new"
chcon u:object_r:cameraserver_exec:s0 "$target.new"
/system/bin/linker --list "$target.new" > /data/local/tmp/cameraserver-jpeg-unlock-dependencies.txt
am force-stop com.android.camera2
stop cameraserver
stopped=1
mv "$target.new" "$target"
restorecon "$target"
[ "$(file_sha "$target")" = "$2" ]
