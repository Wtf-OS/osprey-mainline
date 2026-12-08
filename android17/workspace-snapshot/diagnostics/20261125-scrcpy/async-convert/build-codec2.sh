#!/bin/bash
# Build the three Venus Codec2 libraries from the saved scoped recipes and stage them as SET
# (RUNPATH=$ORIGIN like the device runtime, plus SHA256SUMS). Run in WSL: bash build-codec2.sh SET
set -euo pipefail
set_name=$1
here=$(cd "$(dirname "$0")" && pwd)
root=~/osprey-port/lineage
cd "$root"
for spec in common:scrcpy-conversion components:scrcpy-codec2 v4l2:scrcpy-layout; do
    part=${spec%%:*} graph=${spec#*:} name=libv4l2_codec2_${spec%%:*}
    out=out/soong/.intermediates/external/v4l2_codec2/$part/$name/android_vendor_arm_armv8-a_cortex-a53_shared/$name.so
    prebuilts/build-tools/linux-x86/bin/ninja -f ../$graph-scoped/recipes.ninja -j4 "$out" | grep -v '^\[' || true
    mkdir -p "$here/$set_name"
    cp "$out" "$here/$set_name/$name.so"
    patchelf --set-rpath '$ORIGIN' "$here/$set_name/$name.so"
    [ "$(patchelf --print-rpath "$here/$set_name/$name.so")" = '$ORIGIN' ]
done
cd "$here/$set_name" && sha256sum *.so > SHA256SUMS && cut -c1-16,65- SHA256SUMS
