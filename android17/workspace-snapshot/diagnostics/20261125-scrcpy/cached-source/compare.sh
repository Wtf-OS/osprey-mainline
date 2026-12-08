#!/bin/bash
cd /mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/diagnostics/20261125-scrcpy/cached-source/out
R=$HOME/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin
ls -l orig
for f in libminigbm_gralloc.so libminigbm_gralloc_msm.so; do
    echo "== $f"
    diff <($R/llvm-readelf -d orig/$f | grep -E 'NEEDED|SONAME') <($R/llvm-readelf -d $f | grep -E 'NEEDED|SONAME') && echo deps-same
    diff <($R/llvm-nm -D --defined-only orig/$f | cut -c10- | sort) <($R/llvm-nm -D --defined-only $f | cut -c10- | sort) && echo exports-same
    strings $f | grep -c 'CPU_PREP failed'
done
echo "== msm.ko"
$R/llvm-readelf -S orig/msm.ko | grep -cE '\.debug'
$R/llvm-readelf -S msm.ko | grep -cE '\.debug'
diff <(strings orig/msm.ko | grep -E '^(vermagic|depends|name)=') <(strings msm.ko | grep -E '^(vermagic|depends|name)=') && echo modinfo-same
