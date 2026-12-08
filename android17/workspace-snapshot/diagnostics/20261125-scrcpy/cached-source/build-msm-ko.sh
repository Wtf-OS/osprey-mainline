#!/bin/bash
# Rebuild kernel modules for the kernel running on the phone and stage a stripped msm.ko.
# The phone runs 7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty, built from the tree that
# later became commits up to 231600bbd; keep that release string so the module loads.
# Usage: build-msm-ko.sh [verify]   (verify = build without the cache patch and compare srcversion)
set -euo pipefail
port=$HOME/osprey-port
src=$port/linux-mainline-osprey
here=/mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/20261125-scrcpy/cached-source
release=7.0.0-osprey-mainline-probe-g2e24842f95a0-dirty
export PATH="$port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin:$PATH"
if [ "${1:-}" = verify ]; then
    git -C "$src" diff -- drivers/gpu/drm/msm/msm_gem.c > "$here/msm_gem-cache.patch"
    git -C "$src" checkout -- drivers/gpu/drm/msm/msm_gem.c
fi
make -C "$src" O="$port/mainline-a16-out" ARCH=arm64 LLVM=1 KALLSYMS_EXTRA_PASS=1 \
    KERNELRELEASE="$release" -j8 modules 2>&1 |
    grep -vE '^  (CC|LD|AR|MODPOST|INSTALL|CALL|CHK|UPD|GEN)' | tail -8
ko=$port/mainline-a16-out/drivers/gpu/drm/msm/msm.ko
strings "$ko" | grep -E '^(vermagic|srcversion)='
if [ "${1:-}" = verify ]; then
    git -C "$src" apply "$here/msm_gem-cache.patch"
    exit
fi
mkdir -p "$here/out"
llvm-strip --strip-debug -o "$here/out/msm.ko" "$ko"
sha256sum "$here/out/msm.ko"
