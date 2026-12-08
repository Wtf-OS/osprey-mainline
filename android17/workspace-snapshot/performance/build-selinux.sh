#!/bin/bash
set -eo pipefail
cd "$HOME/osprey-port/lineage"
export USE_CCACHE=1 CCACHE_EXEC=/usr/bin/ccache GOMAXPROCS=4 GOMEMLIMIT=8GiB SOONG_BUILD_MEMORY_LIMIT_BYTES=8589934592
source build/envsetup.sh
lunch lineage_osprey cp2a userdebug
m -j8 selinux_policy iptables > "$HOME/osprey-port/build-selinux.log" 2>&1
