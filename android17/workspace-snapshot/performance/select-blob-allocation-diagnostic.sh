#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getenforce)" = Enforcing ]
case "$1" in trial|restore) ;; *) exit 2;; esac
current=$(sha256sum /vendor/lib/libminigbm_gralloc.so | cut -d ' ' -f1)
[ "$current" = 30bbdadb5e47ca44fade59e3b1584700771dc5146e6000bd7912409551c86b14 ] || [ "$current" = b9c4585ea4741c341f2ed695e6762ff14ce0a645e2473a4693b4e9be28b2262f ] || [ "$current" = 3605e30f1d96fc408fe96d33e4c18a70a6b07ebde3267a23364904b08ee2bcf6 ]
if [ "$1" = trial ]; then src=/data/local/tmp/libminigbm_gralloc-blob-allocation-diagnostic.so; expected=b9c4585ea4741c341f2ed695e6762ff14ce0a645e2473a4693b4e9be28b2262f; else src=/data/local/tmp/libminigbm_gralloc-before-cpu-blob.so; expected=30bbdadb5e47ca44fade59e3b1584700771dc5146e6000bd7912409551c86b14; fi
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/libminigbm_gralloc.so /data/local/tmp/libminigbm_gralloc-cpu-blob-transaction.so
current=$(sha256sum /vendor/lib/libminigbm_gralloc_msm.so | cut -d ' ' -f1)
[ "$current" = 1867ef2e363a8dd5f4eb415902b6c1a66217975fdfdf4055df021d704bb35af9 ] || [ "$current" = 0d1228f25bed3f6e84173b0223647482503a7e243cb0c6f3b675d5935f87b3a0 ] || [ "$current" = 013393d9b3f161024bd38af0db04f3a9b7b284a462c8a20420b350366063881a ]
if [ "$1" = trial ]; then src=/data/local/tmp/libminigbm_gralloc_msm-blob-allocation-diagnostic.so; expected=0d1228f25bed3f6e84173b0223647482503a7e243cb0c6f3b675d5935f87b3a0; else src=/data/local/tmp/libminigbm_gralloc_msm-before-cpu-blob.so; expected=1867ef2e363a8dd5f4eb415902b6c1a66217975fdfdf4055df021d704bb35af9; fi
[ "$(sha256sum "$src" | cut -d ' ' -f1)" = "$expected" ]
cp /vendor/lib/libminigbm_gralloc_msm.so /data/local/tmp/libminigbm_gralloc_msm-cpu-blob-transaction.so
am force-stop com.android.camera2
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/libminigbm_gralloc-cpu-blob-transaction.so /vendor/lib/libminigbm_gralloc.so
  chmod 0644 /vendor/lib/libminigbm_gralloc.so
  restorecon /vendor/lib/libminigbm_gralloc.so
  cp /data/local/tmp/libminigbm_gralloc_msm-cpu-blob-transaction.so /vendor/lib/libminigbm_gralloc_msm.so
  chmod 0644 /vendor/lib/libminigbm_gralloc_msm.so
  restorecon /vendor/lib/libminigbm_gralloc_msm.so
 fi
 sync
 mount -o remount,ro / || status=1
 start vendor.camera-provider-2-4
 start cameraserver
 exit "$status"
}
trap cleanup EXIT
# Keep the inode linked while old processes still map this library.
for library in libminigbm_gralloc libminigbm_gralloc_msm; do
 ln "/vendor/lib/$library.so" "/vendor/lib/$library.so.cpu-blob-old-inode-$$"
done
stop cameraserver
stop vendor.camera-provider-2-4
[ "$(getprop init.svc.cameraserver)" = stopped ]
[ "$(getprop init.svc.vendor.camera-provider-2-4)" = stopped ]
if [ "$1" = trial ]; then src=/data/local/tmp/libminigbm_gralloc-blob-allocation-diagnostic.so; expected=b9c4585ea4741c341f2ed695e6762ff14ce0a645e2473a4693b4e9be28b2262f; else src=/data/local/tmp/libminigbm_gralloc-before-cpu-blob.so; expected=30bbdadb5e47ca44fade59e3b1584700771dc5146e6000bd7912409551c86b14; fi
cp "$src" /vendor/lib/libminigbm_gralloc.so.new
chmod 0644 /vendor/lib/libminigbm_gralloc.so.new
chown 0:0 /vendor/lib/libminigbm_gralloc.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libminigbm_gralloc.so.new
mv /vendor/lib/libminigbm_gralloc.so.new /vendor/lib/libminigbm_gralloc.so
restorecon /vendor/lib/libminigbm_gralloc.so
[ "$(sha256sum /vendor/lib/libminigbm_gralloc.so | cut -d ' ' -f1)" = "$expected" ]
if [ "$1" = trial ]; then src=/data/local/tmp/libminigbm_gralloc_msm-blob-allocation-diagnostic.so; expected=0d1228f25bed3f6e84173b0223647482503a7e243cb0c6f3b675d5935f87b3a0; else src=/data/local/tmp/libminigbm_gralloc_msm-before-cpu-blob.so; expected=1867ef2e363a8dd5f4eb415902b6c1a66217975fdfdf4055df021d704bb35af9; fi
cp "$src" /vendor/lib/libminigbm_gralloc_msm.so.new
chmod 0644 /vendor/lib/libminigbm_gralloc_msm.so.new
chown 0:0 /vendor/lib/libminigbm_gralloc_msm.so.new
chcon u:object_r:vendor_file:s0 /vendor/lib/libminigbm_gralloc_msm.so.new
mv /vendor/lib/libminigbm_gralloc_msm.so.new /vendor/lib/libminigbm_gralloc_msm.so
restorecon /vendor/lib/libminigbm_gralloc_msm.so
[ "$(sha256sum /vendor/lib/libminigbm_gralloc_msm.so | cut -d ' ' -f1)" = "$expected" ]
complete=1
