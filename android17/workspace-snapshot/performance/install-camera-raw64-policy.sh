#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/etc/selinux/precompiled_sepolicy | grep -q '^f78ef70ac7fb08ba442e8e973c6604ce6693ca06ea4d1e0fbfca7ace4ec7ef12 '
sha256sum /data/local/tmp/raw64-policy/precompiled_sepolicy | grep -q '^618fae8fca42919f3ed061d472e263e8d1a59c907eb5688fcede5a59bbfaaae0 '
sha256sum /vendor/etc/selinux/vendor_sepolicy.cil | grep -q '^44fd46cb89d2d52840a29343b3437c94b5908944f4a17e600d344822e2da804c '
sha256sum /data/local/tmp/raw64-policy/vendor_sepolicy.cil | grep -q '^0ac7498341c226546f9ff92ab894208b48a1b8a36381cb50c466d8bf81ad16bf '
sha256sum /vendor/etc/selinux/vendor_file_contexts | grep -q '^265ab651d6b6dca9f77f7e7cc90bd3e7e622cb94f5d9760c95ea75c44fdd27da '
sha256sum /data/local/tmp/raw64-policy/vendor_file_contexts | grep -q '^e700ddac2a98a1d23a5a1e358249ae7efe2bc7eb50bf2e3521df60a674c27a07 '
mkdir -p /data/local/tmp/raw64-policy-before
cp /vendor/etc/selinux/precompiled_sepolicy /data/local/tmp/raw64-policy-before/precompiled_sepolicy
cp /vendor/etc/selinux/vendor_sepolicy.cil /data/local/tmp/raw64-policy-before/vendor_sepolicy.cil
cp /vendor/etc/selinux/vendor_file_contexts /data/local/tmp/raw64-policy-before/vendor_file_contexts
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/raw64-policy-before/precompiled_sepolicy /vendor/etc/selinux/precompiled_sepolicy
  cp /data/local/tmp/raw64-policy-before/vendor_sepolicy.cil /vendor/etc/selinux/vendor_sepolicy.cil
  cp /data/local/tmp/raw64-policy-before/vendor_file_contexts /vendor/etc/selinux/vendor_file_contexts
 fi
 sync
 mount -o remount,ro / || status=1
 exit "$status"
}
trap cleanup EXIT
cp /data/local/tmp/raw64-policy/precompiled_sepolicy /vendor/etc/selinux/precompiled_sepolicy
chmod 0644 /vendor/etc/selinux/precompiled_sepolicy
restorecon /vendor/etc/selinux/precompiled_sepolicy
cp /data/local/tmp/raw64-policy/vendor_sepolicy.cil /vendor/etc/selinux/vendor_sepolicy.cil
chmod 0644 /vendor/etc/selinux/vendor_sepolicy.cil
restorecon /vendor/etc/selinux/vendor_sepolicy.cil
cp /data/local/tmp/raw64-policy/vendor_file_contexts /vendor/etc/selinux/vendor_file_contexts
chmod 0644 /vendor/etc/selinux/vendor_file_contexts
restorecon /vendor/etc/selinux/vendor_file_contexts
sha256sum /vendor/etc/selinux/precompiled_sepolicy | grep -q '^618fae8fca42919f3ed061d472e263e8d1a59c907eb5688fcede5a59bbfaaae0 '
sha256sum /vendor/etc/selinux/vendor_sepolicy.cil | grep -q '^0ac7498341c226546f9ff92ab894208b48a1b8a36381cb50c466d8bf81ad16bf '
sha256sum /vendor/etc/selinux/vendor_file_contexts | grep -q '^e700ddac2a98a1d23a5a1e358249ae7efe2bc7eb50bf2e3521df60a674c27a07 '
complete=1
