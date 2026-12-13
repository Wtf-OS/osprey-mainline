#!/system/bin/sh
set -eu
src=/data/local/tmp/osprey-hardware-v21.sh
dst=/vendor/bin/osprey-hardware.sh
[ "$(sha256sum "$dst" | cut -d ' ' -f 1)" = bc90d83f7b72ae895d755e9223e4f6555b80dcbe99c00bd78bc4ea5eeb8abae5 ]
[ "$(sha256sum "$src" | cut -d ' ' -f 1)" = 29f8b7b42aaafd6b66c71a2afa6ced9939b0dac7d69f52b825acb1f8e87bbbd5 ]
cp "$src" "$dst.new"
chmod 0755 "$dst.new"
chown 0:2000 "$dst.new"
chcon u:object_r:vendor_file:s0 "$dst.new"
mv "$dst.new" "$dst"
sync
echo FUSE_V21_PERSISTED
