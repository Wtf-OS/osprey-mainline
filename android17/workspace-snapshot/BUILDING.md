# Android 17 mainline build

Run `bash android17-port/build.sh` from WSL. Keep the kernel checkout at
`~/osprey-port/linux-mainline-osprey`, Android at `~/osprey-port/lineage`, and
lk2nd at `~/osprey-port/lk2nd`.

The script incrementally builds the mainline kernel and modules, the complete
camera/audio/display DT include chain with MPSS enabled, and lk2nd. Kernel output
continues to use `mainline-a16-out` to preserve the existing incremental cache.
The name of that directory does not select Android 16.

`prepare-kernel.py` verifies the DTB's modem, camera and ramoops nodes and every
selected module's vermagic. It produces `mainline-boot/boot-mainline.img` and
`kernel-artifacts.json` in the device tree. There is no initramfs: the existing
first-stage init is installed in the system root by the packer.

The ROM packer consumes those artifacts instead of the Android 16 checkpoint and
the modem/sensor probe images. It validates the product's installed modules,
GNSS service and USB configuration. LLVM stripping uses the active Android release
configuration, rather than a hardcoded toolchain version.

The final TWRP ZIP preserves Data and uses 16 MiB system chunks, partition-size
checks and full-image hashes. A fresh kernel build does not flash the phone.
Keep compiler caches and current build outputs when freeing WSL space; at least
one additional 2.4 GB raw system image must fit during packaging.

## Repack the current staged product

After scoped component builds have updated the product, run these in WSL:

```sh
python3 android17-port/performance/audit-rom-image-inputs.py
python3 android17-port/performance/rebuild-rom-image.py
python3 android17-port/package.py
```

This rebuilds the filesystem and full TWRP ZIP from the existing compiled Android
17 platform and staged runtime. It does not compile unrelated pending source
changes. The image list comes from the current Ninja graph; obsolete Camera2
external JNI links are excluded because its scoped APK embeds those libraries.
Current installed SELinux file contexts are compiled into filesystem labels.
The packer still rejects stale camera, Codec2, kernel and policy payloads.
Keep at least 7 GiB free in WSL for this path.
