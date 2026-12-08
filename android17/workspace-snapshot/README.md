# Osprey Android 17 preflight

Status: A17 boots on osprey mainline. USB ADB and Wi-Fi Internet are working; hardware regression checks remain incomplete.

## Candidate base

- LineageOS `lineage-24.0`, manifest commit
  `2a50ca061bffe4e73918ae2e0b99b7a05f647154`.
- The manifest selects AOSP `android-17.0.0_r1`.
- Intended hardware baseline: the existing osprey ARM64 Linux 7 mainline
  kernel, with ARM32 Android userspace and the A16 mainline device integration.
- Migration uses `/home/debian/osprey-port/lineage`; the phone is unchanged.

The initial attempt to reference the shallow A16 object cache failed while
fetching the manifest because parent objects were missing. Initializing an
independent shallow manifest succeeded, but the unused `lineage24` checkout was
subsequently removed. Only the manifest had been initialized; no full source
checkout was downloaded there.

## Initial source findings

Downloaded files and their source URLs are recorded in `upstream-audit.json`;
copies are in `audit-inputs/`.

- Build/Soong still contain ARM32 architecture support, and Bionic/ART still
  have ARM-specific source configuration. This is not proof that a complete
  32-bit osprey product will build or run.
- `config.mk` retains 4 KiB binary alignment for low-memory/32-bit targets;
  the inspected rule does not force our target to use 16 KiB pages.
- Camera provider HIDL 2.4 service and implementation modules still exist
  in `hardware/interfaces`. Our libcamera HAL still needs ABI/runtime checks.
- The manifest still includes Mesa, minigbm, drm_hwcomposer and libhidl.
  Osprey changes must be compared with A17 before being carried forward.

## Storage and next steps

The WSL filesystem initially had about 43 GiB free; the existing A16 `.repo`
uses about 44 GiB. Clearing the generated `out` recovered 66.1 GiB and left
about 109 GiB free. The A16 `system.img` was copied and SHA256-verified under
`../android16-backup-before17/out-artifacts/`; existing recovery packages remain
outside `out`. This image is a build artifact, not a dump of the latest installed
phone state. The 11.9 GB ccache was retained and its limit increased to 40 GB.
Source caches were preserved. After source/toolchain sync, about 80 GiB remained.
The first `systemimage` build was started with `-j8` and ccache on 2026-10-11.
Compilation may still take hours; cache entries from the previous compiler may not match.

Migration record:

1. Preserve the A16 source state, installed-ROM recovery artifacts and local
   patches, including commits not available in published forks.
2. Update the existing source checkout to A17, retaining its `.repo` cache.
3. Port device/graphics/camera/Wi-Fi changes on `lineage-24.0-mainline`, checking
   each against the new upstream code.
4. Build the ARM32 product with the existing mainline hardware baseline.
5. Package a normal recovery ZIP and start with init/ADB/zygote/SystemUI
   diagnostics before hardware regression checks.

Official references:

- [Android 17 release](https://developer.android.com/blog/posts/android-17-is-here)
- [LineageOS 24.0 manifest](https://github.com/LineageOS/android/blob/lineage-24.0/default.xml)

## A17 patch transfer

All exported changes are accounted for in `replay-results.json`.
The old ashmem ioctl/memfd workaround and fixed HIDL lookup delay were omitted
because A17 removed those paths upstream. LMKD was adapted without restoring
removed v1 memory-pressure code; minigbm retains the new `drv_create` signature
and upstream buffer ownership guard. Device branches preserve the current A16
hardware integration. No phone flashing or new public pushes were performed.

## First build fixes

- `cp2a` selects final Android 17 / SDK 37. These sources do not include `cp3a`.
- Removed light HIDL 2.0 requires an AIDL replacement; the device now exposes its
  actual panel backlight through Lights AIDL V1, preserving RGB brightness weights.
- Soong exhausted 24 GiB RAM plus 6 GiB swap; a host-only opt-in Go heap limit
  of 16 GiB is configured in `build.sh`. This can trade CPU time for lower memory.
- `package.py` reuses the validated v24 mainline boot and requires exact module
  source hashes plus installed hashes after the build's LLVM `--strip-debug`.
  It prepares a normal TWRP ZIP without initramfs and a separate rollback
  ZIP, backing up boot/system into `osprey-a17-backup` before installation.
  Module checks passed against the completed A17 image.

Soong graph generation succeeded after the heap limit (4m48s). An additional
8 GiB swap file was temporarily used, then disabled and removed after Soong
finished. The backlight AIDL executable
has the `hal_light_default_exec` SELinux label; device tests remain pending.

The build now uses `SOONG_NINJA=ninja` to avoid Siso's large resident graph.
The old supplicant `aidl/vendor` init source was updated to its A17 location.
`build.sh` runs `package.py` only after a successful system image build.
The A17 system image build completed successfully in 3h50m13s.
A17 has not been booted on the phone; hardware validation remains pending.

## Build continuation: canonical line endings

The first module build reached 51,255 / 157,733 actions before stable AIDL
hash verification failed. The WSL global `core.autocrlf=true` converted new
A17 checkouts to CRLF. `normalize.py` restored 66,965 clean tracked LF text
files and set repository-local `core.autocrlf=false`; no actual local edits
were overwritten. The failing SDV AIDL files now exactly match upstream Git
blobs, and the original `aidl_hash_tool verify_hash` command passes unchanged.
The failed build log is preserved as `android17-build-before-lf.log` in WSL.
Generated output and ccache remain intact.

## First packaged build

The experimental A17 v1 TWRP ZIP is complete (790,697,450 bytes).
ZIP CRCs and the reconstructed boot/system SHA-256 hashes were verified.
The separate rollback ZIP uses the installer-created backup. Packaging used
WSL scratch space; temporary raw images were removed after verification.
Old donor/A16 packaging raw images were removed, reclaiming 4.94 GiB.
The current build output, ccache, source checkout and toolchains were retained.
This build has not been installed or booted on the phone.

## A17 v4: first-stage init

The first boot failed at PID1 with `Second-stage init requires an argument to main()`.
A17 separates static first-stage init from `/system/bin/init`; the root symlink
started the second-stage binary without its required argument. `build.sh` now
builds `init_first_stage` alongside `systemimage`. `package.py` installs that
static executable at `/init` in the raw System filesystem, with mode 0750 and
`init_exec` SELinux label. It does not add an initramfs or skip SELinux setup.
The v4 delta ZIP was installed in TWRP. Full v4 ZIP CRC and reconstructed
System SHA-256 checks passed; hardware boot validation remains pending.
The earlier diagnostic wrapper is not used in the full v4 image.

## A17 v5/v6 boot fixes

The ARM32 netd self-test assumed Linux >= 6.13 handles compat getsockopt BPF
hooks. Our Linux 7 mainline socket path still bypasses those hooks for compat
syscalls. The test now respects the existing osprey mainline compatibility
property; BPF map/program loading and attachment checks remain enabled.
The rebuilt, identically signed networking CAPEX is included by the packager.

After that fix, SurfaceFlinger repeatedly aborted importing a writable BGRA
screen buffer: Skia's OpenGL AHardwareBuffer path treats this format as an
external texture, which cannot be a render target. The device now selects
RGBA composition (format 1), supported by minigbm and Skia OpenGL. This is a
device configuration change, not removal of SurfaceFlinger's fatal checks.

The change is installed persistently on the phone. USB ADB reports boot complete,
SurfaceFlinger retained PID 639 during observation, Wi-Fi obtained an address and
Android marked the network VALIDATED. The user confirmed the GUI and touch work.
Logs and the user's Android-version screenshot are in `first-boot/`.

Some optional BPF telemetry still needs kernel BTF or Android-specific tracepoints.
This does not establish full BPF feature parity, camera quality, or daily-use stability.
The full v6 System image/package build succeeded. ZIP CRCs and reconstructed
boot/System SHA-256 hashes passed. Temporary raw images were removed from WSL.
