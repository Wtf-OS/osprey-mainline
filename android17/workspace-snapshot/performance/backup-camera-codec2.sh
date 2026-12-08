#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
backup=/data/local/tmp/codec2-rollback
mkdir -p "$backup"
[ ! -e "$backup/before.tar" ] || { echo 'Existing rollback retained'; exit 0; }
: > "$backup/existing-paths.txt"
: > "$backup/new-paths.txt"
while IFS= read -r path; do
    case "$path" in /vendor/lib/venus-codec2/*.so|/vendor/lib/modules/venus-enc.ko|/vendor/bin/hw/android.hardware.media.c2-service-v4l2|/vendor/etc/*) ;; *) exit 1;; esac
    case "$path" in *..*) exit 1;; esac
    if [ -e "$path" ]; then
        echo "${path#/}" >> "$backup/existing-paths.txt"
    else
        echo "$path" >> "$backup/new-paths.txt"
    fi
done < /data/local/tmp/camera-codec2-paths.txt
tar -cf "$backup/before.tar" -C / -T "$backup/existing-paths.txt"
sha256sum "$backup/before.tar" > "$backup/archive.sha256"
echo 'Read-only vendor inventory and rollback snapshot prepared.'
