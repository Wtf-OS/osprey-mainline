#!/sbin/sh
set -e

echo 'f8e62b96a559f909fb3c06a8b4f43c0a11e2f8562399969b8867d07428513cd1  /tmp/init.qcom.rc' | sha256sum -c -
echo '21bce550bacdb79551a576d520d122ba38b8acfb9148fc8d18e71e694bcddbf5  /tmp/init.mmi.usb.rc' | sha256sum -c -

mkdir -p /system_root
if ! grep -q ' /system_root ' /proc/mounts; then
    mount -t ext4 -o rw /dev/block/bootdevice/by-name/system /system_root
fi
mount -o remount,rw /system_root

if ! grep -q ' /cache ' /proc/mounts; then
    mount -t ext4 /dev/block/bootdevice/by-name/cache /cache
fi

dir=/system_root/system/vendor/etc/init/hw
backup=/cache/osprey-init-backup-20261003
[ -f "$dir/init.qcom.rc" ] && [ -f "$dir/init.mmi.usb.rc" ] || exit 1
mkdir -p "$backup"

install_rc() {
    name="$1"
    old="$2"
    new="$3"
    current=$(sha256sum "$dir/$name" | cut -c1-64)
    if [ "$current" = "$new" ]; then
        echo "$name already installed"
        return
    fi
    [ "$current" = "$old" ] || { echo "Unexpected $name: $current"; exit 1; }
    [ -f "$backup/$name" ] || cp -p "$dir/$name" "$backup/$name"
    cp "/tmp/$name" "$dir/.$name.new"
    chown 0:0 "$dir/.$name.new"
    chmod 0644 "$dir/.$name.new"
    chcon u:object_r:vendor_configs_file:s0 "$dir/.$name.new"
    mv -f "$dir/.$name.new" "$dir/$name"
    [ "$(sha256sum "$dir/$name" | cut -c1-64)" = "$new" ]
}

install_rc init.qcom.rc \
    6a6004b3fba68936ba60a8341e6af913e202e67369f5168cb20718bd0c840716 \
    f8e62b96a559f909fb3c06a8b4f43c0a11e2f8562399969b8867d07428513cd1
install_rc init.mmi.usb.rc \
    94e0b5f70d681fffec7971ddae56241655b94daf192a1fe2089fc7c26331085d \
    21bce550bacdb79551a576d520d122ba38b8acfb9148fc8d18e71e694bcddbf5

sync
echo "Installed. Backup: $backup"
