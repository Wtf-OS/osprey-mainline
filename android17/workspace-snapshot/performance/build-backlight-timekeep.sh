#!/bin/bash
set -euo pipefail
cd "$HOME/osprey-port/lineage"
# Use the existing host-memory control in this checkout's soong_build.
export SOONG_BUILD_MEMORY_LIMIT_BYTES=17179869184
source build/envsetup.sh
lunch lineage_osprey-cp2a-userdebug
m -j4 TimeKeep timekeep precompiled_sepolicy vendor_file_contexts \
  vendor_sepolicy.cil vendor_property_contexts vendor_seapp_contexts
