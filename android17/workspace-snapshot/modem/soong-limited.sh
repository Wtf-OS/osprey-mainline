#!/bin/bash
set -euo pipefail
cd /home/debian/osprey-port/lineage
export GOMAXPROCS=8 GOMEMLIMIT=12GiB GOGC=50
out/host/linux-x86/bin/soong_build \
 --top "$PWD" --soong_out out/soong --out out \
 --soong_variables out/soong/soong.lineage_osprey.variables \
 -o out/soong/build.lineage_osprey.ninja --incremental-build-actions \
 --kati_suffix -lineage_osprey --kati_enabled \
 -l out/.module_paths/Android.bp.list \
 --available_env out/soong/soong.environment.available \
 --used_env out/soong/soong.environment.used.lineage_osprey.build Android.bp \
 > /home/debian/osprey-port/modem-tools/soong-limited.log 2>&1
