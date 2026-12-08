# Run on the phone as root: sh install-libcutils.sh new|orig
set -e
cd /data/local/tmp/cutils
T=/system/lib/libcutils.so
ORIG=8fba8dca47013e13f5e31edbe36795b70fe0585012164c9b6dedc05d63f4b933
NEW=5e87be5f69933b1f02863a98fd73f7df2c085a44816a76e020db3f44b418156d
case "$1" in new) SRC=libcutils.so; WANT=$NEW ;; orig) SRC=libcutils.so.orig; WANT=$ORIG ;; *) exit 2 ;; esac
CUR=$(sha256sum $T | cut -d' ' -f1)
[ "$CUR" = "$ORIG" ] || [ "$CUR" = "$NEW" ] || { echo "unexpected $T $CUR"; exit 1; }
[ "$(sha256sum $SRC | cut -d' ' -f1)" = "$WANT" ] || { echo "bad staged $SRC"; exit 1; }
[ -f libcutils.so.orig ] || cp -p $T libcutils.so.orig
[ "$(sha256sum libcutils.so.orig | cut -d' ' -f1)" = "$ORIG" ]
LABEL=$(ls -Z $T | awk '{print $1}')
DEV=$(awk '$2=="/"{print $1}' /proc/mounts | head -1)
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
cp $SRC $T.new && chown root:root $T.new && chmod 644 $T.new && chcon $LABEL $T.new && mv $T.new $T || { rm -f $T.new; mount -o remount,ro /; exit 1; }
sync
mount -o remount,ro / || true
sha256sum $T; ls -Z $T
