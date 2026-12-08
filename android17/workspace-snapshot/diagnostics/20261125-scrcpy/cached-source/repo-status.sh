#!/bin/bash
cd ~/osprey-port
for r in linux-mainline-osprey lineage/external/minigbm lineage/device/motorola/msm8916-common lineage/device/motorola/osprey lineage/external/v4l2_codec2 lineage/frameworks/av; do
    echo "== $r [$(git -C "$r" branch --show-current)] upstream=$(git -C "$r" rev-parse --abbrev-ref '@{u}' 2>/dev/null)"
    git -C "$r" log -3 --format='%h %an <%ae> | %s'
    git -C "$r" -c core.filemode=false status --short | head -8
done
sed -n 80,110p lineage/device/motorola/msm8916-common/mainline-boot/init.osprey.rc
grep -n "init.osprey.rc\|mainline-boot" lineage/device/motorola/msm8916-common/mainline.mk | head
