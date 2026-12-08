# fs-verity on osprey Android 17

The kernel build script and seed configuration now enable `CONFIG_FS_VERITY`.
Builtin signature verification is not required for the framework's file
integrity setup and is left disabled.

The installed data partition is ext4 (`mmcblk0p42`, UUID
`36106305-7e9d-4e86-8300-154d653f0d41`). Its superblock currently has
RO_COMPAT `0x7b`, without the verity bit `0x8000`. Kernel support alone
cannot enable protection of runtime permissions and package restrictions.

The recovery partition was read directly and its kernel decompressed:
`Linux version 3.10.108-minimal-ge36d1a6e018`, built June 4, 2022.
It cannot mount an ext4 filesystem with the verity feature read/write.
Enabling verity on data therefore requires either a compatible recovery
or acceptance of this limitation. Do not change the mounted data partition
with tune2fs or clear the feature after protected files exist.

Once compatible recovery is available, the data filesystem must be cleanly
unmounted before enabling the feature with a current `tune2fs -O verity`.
Do not format data, change unrelated ext4 features, or disable the framework's
integrity checks to suppress its log messages.

Data feature activation is pending the user's recovery choice.

The official `twrp-3.7.0_9-0-osprey.img` was downloaded and decompressed too.
SHA256: `35471c9acd7e097becfe10844b0ccbe2566efeef5357dc65854432c18e3ac741`.
It has the same `3.10.108-minimal-ge36d1a6e018` kernel, built October 6,
2022. Updating to this image does not solve ext4 verity compatibility.

The mainline kernel with `CONFIG_FS_VERITY=y` and matching modules built
successfully. The install payload is staged in `cpu-diagnostic`; neither
this kernel nor an ext4 data feature change has been installed yet.
