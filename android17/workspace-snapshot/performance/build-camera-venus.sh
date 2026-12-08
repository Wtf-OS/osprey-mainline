#!/bin/bash
set -eo pipefail
cd /home/debian/osprey-port/lineage
export USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache CCACHE_DIR=/home/debian/.cache/ccache
export SOONG_NINJA=ninja GOMAXPROCS=4 GOMEMLIMIT=8GiB SOONG_BUILD_MEMORY_LIMIT_BYTES=8589934592
source build/envsetup.sh
lunch lineage_osprey cp2a userdebug
m -j4 android.hardware.media.c2-service-v4l2 libc2plugin_store
