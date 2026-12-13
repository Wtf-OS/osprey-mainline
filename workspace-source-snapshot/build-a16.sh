#!/bin/bash
set -euo pipefail
cd /home/debian/osprey-port/lineage
export USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache
export NINJA_STATUS='[%f/%t %p] '
/usr/bin/ccache -M 20G
# envsetup accesses unset variables internally.
set +u
source build/envsetup.sh
lunch lineage_osprey trunk_staging userdebug
m -j8 systemimage 2>&1 | tee /home/debian/osprey-port/android16-build.log
