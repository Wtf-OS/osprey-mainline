#!/system/bin/sh
set -eu
[ "$(getprop ro.product.device)" = osprey ]
[ "$(getprop ro.build.version.sdk)" = 37 ]
[ "$(getenforce)" = Enforcing ]
sha256sum /vendor/etc/selinux/precompiled_sepolicy | grep -q '^618fae8fca42919f3ed061d472e263e8d1a59c907eb5688fcede5a59bbfaaae0 '
sha256sum /data/local/tmp/jpeg64-policy/precompiled_sepolicy | grep -q '^7dd56a95028a67637929b91caec691039550d3b1fe323c4a133b312d31fb2070 '
sha256sum /vendor/etc/selinux/vendor_sepolicy.cil | grep -q '^0ac7498341c226546f9ff92ab894208b48a1b8a36381cb50c466d8bf81ad16bf '
sha256sum /data/local/tmp/jpeg64-policy/vendor_sepolicy.cil | grep -q '^4d05e8678f6944b9a60fb6b38eef1a625409a7a6e92414470ad5a7fd8fdfd4c4 '
sha256sum /vendor/etc/selinux/vendor_file_contexts | grep -q '^e700ddac2a98a1d23a5a1e358249ae7efe2bc7eb50bf2e3521df60a674c27a07 '
sha256sum /data/local/tmp/jpeg64-policy/vendor_file_contexts | grep -q '^adbdedfc80557b2a2ae7398d65992f099e83652415d610c884b9e477c9e08e91 '
mkdir -p /data/local/tmp/jpeg64-policy-before
cp /vendor/etc/selinux/precompiled_sepolicy /data/local/tmp/jpeg64-policy-before/precompiled_sepolicy
cp /vendor/etc/selinux/vendor_sepolicy.cil /data/local/tmp/jpeg64-policy-before/vendor_sepolicy.cil
cp /vendor/etc/selinux/vendor_file_contexts /data/local/tmp/jpeg64-policy-before/vendor_file_contexts
blockdev --setrw /dev/block/mmcblk0p41
mount -o remount,rw /
complete=0
cleanup() {
 status=$?
 set +e
 if [ "$complete" != 1 ]; then
  cp /data/local/tmp/jpeg64-policy-before/precompiled_sepolicy /vendor/etc/selinux/precompiled_sepolicy
  cp /data/local/tmp/jpeg64-policy-before/vendor_sepolicy.cil /vendor/etc/selinux/vendor_sepolicy.cil
  cp /data/local/tmp/jpeg64-policy-before/vendor_file_contexts /vendor/etc/selinux/vendor_file_contexts
 fi
 sync
 mount -o remount,ro / || status=1
 exit "$status"
}
trap cleanup EXIT
cp /data/local/tmp/jpeg64-policy/precompiled_sepolicy /vendor/etc/selinux/precompiled_sepolicy
chmod 0644 /vendor/etc/selinux/precompiled_sepolicy
restorecon /vendor/etc/selinux/precompiled_sepolicy
cp /data/local/tmp/jpeg64-policy/vendor_sepolicy.cil /vendor/etc/selinux/vendor_sepolicy.cil
chmod 0644 /vendor/etc/selinux/vendor_sepolicy.cil
restorecon /vendor/etc/selinux/vendor_sepolicy.cil
cp /data/local/tmp/jpeg64-policy/vendor_file_contexts /vendor/etc/selinux/vendor_file_contexts
chmod 0644 /vendor/etc/selinux/vendor_file_contexts
restorecon /vendor/etc/selinux/vendor_file_contexts
sha256sum /vendor/etc/selinux/precompiled_sepolicy | grep -q '^7dd56a95028a67637929b91caec691039550d3b1fe323c4a133b312d31fb2070 '
sha256sum /vendor/etc/selinux/vendor_sepolicy.cil | grep -q '^4d05e8678f6944b9a60fb6b38eef1a625409a7a6e92414470ad5a7fd8fdfd4c4 '
sha256sum /vendor/etc/selinux/vendor_file_contexts | grep -q '^adbdedfc80557b2a2ae7398d65992f099e83652415d610c884b9e477c9e08e91 '
complete=1
