#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
stage=/data/local/tmp/venus-codec2-stage
[ -s "$stage/bin/hw/android.hardware.media.c2-service-v4l2" ]
[ -s "$stage/lib/venus-codec2/libv4l2_codec2_v4l2.so" ]
sha256sum -c /data/local/tmp/codec2-rollback/archive.sha256
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
trap 'code=$?; if [ "$code" -ne 0 ]; then sh /data/local/tmp/rollback-camera-codec2.sh; fi; sync; mount -o remount,ro /; exit "$code"' EXIT
mkdir -p /vendor/lib/venus-codec2
for source in "$stage"/lib/venus-codec2/*.so; do
    name=${source##*/}
    cp "$source" "/vendor/lib/venus-codec2/$name.new"
    chmod 0644 "/vendor/lib/venus-codec2/$name.new"
    chown root:root "/vendor/lib/venus-codec2/$name.new"
    chcon u:object_r:vendor_file:s0 "/vendor/lib/venus-codec2/$name.new"
    mv "/vendor/lib/venus-codec2/$name.new" "/vendor/lib/venus-codec2/$name"
done
cp "$stage/lib/modules/venus-enc.ko" /vendor/lib/modules/venus-enc.ko.new
chmod 0644 /vendor/lib/modules/venus-enc.ko.new
chown root:root /vendor/lib/modules/venus-enc.ko.new
chcon u:object_r:vendor_file:s0 /vendor/lib/modules/venus-enc.ko.new
mv /vendor/lib/modules/venus-enc.ko.new /vendor/lib/modules/venus-enc.ko
for relative in bin/hw/android.hardware.media.c2-service-v4l2 etc/init/android.hardware.media.c2-service-v4l2.rc etc/vintf/manifest/android.hardware.media.c2-service-v4l2.xml etc/seccomp_policy/android.hardware.media.c2-default-seccomp_policy etc/media_codecs_c2.xml; do
    target=/vendor/$relative
    mkdir -p "${target%/*}"
    restorecon "${target%/*}"
    [ ! -e "$target" ] || cp "$target" "$stage/${relative##*/}.before"
    cp "$stage/$relative" "$target.new"
    chmod 0644 "$target.new"
    chown root:root "$target.new"
    chcon u:object_r:vendor_configs_file:s0 "$target.new"
    mv "$target.new" "$target"
done
binary=/vendor/bin/hw/android.hardware.media.c2-service-v4l2
chmod 0755 "$binary"
chcon u:object_r:mediacodec_exec:s0 "$binary"
# Persist its standard domain label without granting new domain permissions.
line='/vendor/bin/hw/android\.hardware\.media\.c2-service-v4l2 u:object_r:mediacodec_exec:s0'
grep -q 'android.*hardware.*media.*c2-service-v4l2' /vendor/etc/selinux/vendor_file_contexts || echo "$line" >> /vendor/etc/selinux/vendor_file_contexts
echo 'Codec2 installed with private dependencies; reboot required for init/VINTF discovery.'
