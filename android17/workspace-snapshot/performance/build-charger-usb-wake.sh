#!/bin/bash
set -euo pipefail
port=$HOME/osprey-port
export PATH="$port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin:$PATH"
make -C "$port/linux-mainline-osprey" O="$port/mainline-a16-out" ARCH=arm64 LLVM=1 -j4 \
  drivers/power/supply/fan54046-monitor.ko qcom/msm8916-motorola-osprey-mainline.dtb
