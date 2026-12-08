#!/bin/bash
set -eo pipefail
cd /home/debian/osprey-port/lineage
export USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache GOMAXPROCS=8 GOMEMLIMIT=12GiB SOONG_BUILD_MEMORY_LIMIT_BYTES=12884901888
source build/envsetup.sh
lunch lineage_osprey cp2a userdebug
m -j8 android.hardware.gnss-service.osprey services OspreyMainlineFrameworkOverlay init.usb.configfs.rc ueventd.qcom.rc > /home/debian/osprey-port/build-gps-usb.log 2>&1
