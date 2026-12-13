#!/bin/bash
set -e
cd /home/debian/osprey-port/lineage
export USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache GOMEMLIMIT=18GiB
source build/envsetup.sh
lunch lineage_osprey-trunk_staging-userdebug
m -j4 gralloc.minigbm_msm android.hardware.composer.hwc3-service.drm android.hardware.audio@6.0-impl android.hardware.audio.effect@6.0-impl
