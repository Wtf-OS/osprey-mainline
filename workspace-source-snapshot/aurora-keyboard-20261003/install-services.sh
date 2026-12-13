#!/system/bin/sh
set -eu
echo "9037c87964ab3043e4890a55239b339a8b0f01b9c71537641d610df511e73b8a  /data/local/tmp/aurora-ime-fix/services.jar" | sha256sum -c -
echo "8a96899b6768ef12fea5eb209c6b8ed85819bc51272afefffe3c56d9c8eb16b3  /system/framework/services.jar" | sha256sum -c -
mkdir -p /data/local/tmp/osprey-ime-services-backup-20261003
cp -p /system/framework/services.jar /data/local/tmp/osprey-ime-services-backup-20261003/services.jar
mount -o remount,rw /
trap 'mount -o remount,ro / || true' EXIT
cp /data/local/tmp/aurora-ime-fix/services.jar /system/framework/services.jar.ime-new
chown 0:0 /system/framework/services.jar.ime-new
chmod 644 /system/framework/services.jar.ime-new
chcon u:object_r:system_file:s0 /system/framework/services.jar.ime-new
mv /system/framework/services.jar.ime-new /system/framework/services.jar
sync
echo "9037c87964ab3043e4890a55239b339a8b0f01b9c71537641d610df511e73b8a  /system/framework/services.jar" | sha256sum -c -
