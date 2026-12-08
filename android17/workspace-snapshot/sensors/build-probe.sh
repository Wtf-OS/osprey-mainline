#!/bin/bash
set -euo pipefail
work=/home/debian/osprey-port/sensor-probe
mkdir -p "$work"
cp /mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/sensors/*.c "$work/"
dtc -q -I dts -O dtb -o "$work/overlay" /mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/sensors/probe-overlay.dts
cd "$work"
xxd -i overlay > overlay.h
printf 'obj-m += stml0xx-accel.o overlay-loader.o\n' > Makefile
export PATH=/home/debian/osprey-port/lineage/prebuilts/clang/host/linux-x86/clang-r563880c/bin:$PATH
make -C /home/debian/osprey-port/linux-mainline-osprey O=/home/debian/osprey-port/mainline-a16-out M="$work" ARCH=arm64 LLVM=1 -j2 modules
cp *.ko /mnt/c/Users/mrtol/AndroidStudioProjects/osprey/android17-port/sensors/
