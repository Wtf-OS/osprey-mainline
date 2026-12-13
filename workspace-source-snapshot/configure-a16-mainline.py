from pathlib import Path
import subprocess

root = Path('/home/debian/osprey-port/lineage')
for path in ('device/motorola/osprey', 'device/motorola/msm8916-common'):
    subprocess.run(['git', '-C', str(root / path), 'switch', 'lineage-23.2-mainline'], check=True)

board = root / 'device/motorola/osprey/BoardConfig.mk'
board.write_text('''# Android 16 userspace for osprey with the separately packaged Linux mainline boot.
TARGET_ARCH := arm
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := armeabi-v7a
TARGET_CPU_ABI2 := armeabi
TARGET_CPU_VARIANT := cortex-a53
TARGET_BOARD_PLATFORM := msm8916
TARGET_BOOTLOADER_BOARD_NAME := MSM8916
TARGET_NO_BOOTLOADER := true
TARGET_NO_KERNEL := true
BOARD_USES_QCOM_HARDWARE := false
TARGET_SCREEN_DENSITY := 320

# The device has no separate vendor partition.
TARGET_COPY_OUT_VENDOR := system/vendor
BOARD_SYSTEMIMAGE_PARTITION_SIZE := 2432696320
BOARD_USERDATAIMAGE_PARTITION_SIZE := 4865261568
BOARD_SYSTEMIMAGE_FILE_SYSTEM_TYPE := ext4
BOARD_FLASH_BLOCK_SIZE := 131072
TARGET_USERIMAGES_USE_EXT4 := true

BOARD_WLAN_DEVICE := wlan0
BOARD_WPA_SUPPLICANT_DRIVER := NL80211
BOARD_HOSTAPD_DRIVER := NL80211
WPA_SUPPLICANT_VERSION := VER_0_8_X

MALLOC_SVELTE := true
WITH_DEXPREOPT := true
WITH_DEXPREOPT_DEBUG_INFO := false
WITH_DEXPREOPT_BOOT_IMG_AND_SYSTEM_SERVER_ONLY := true
EXCLUDE_SERIF_FONTS := true
AB_OTA_UPDATER := false
''')
device = root / 'device/motorola/osprey/device.mk'
device.write_text('''$(call inherit-product, device/motorola/msm8916-common/mainline.mk)
$(call inherit-product, $(SRC_TARGET_DIR)/product/product_launched_with_l_mr1.mk)
PRODUCT_AAPT_CONFIG := normal
PRODUCT_AAPT_PREF_CONFIG := xhdpi

PRODUCT_PACKAGES += OspreyMainlineWifiOverlay
PRODUCT_COPY_FILES += \\
    vendor/motorola/osprey/proprietary/vendor/firmware/wlan/prima/WCNSS_qcom_wlan_nv.bin:$(TARGET_COPY_OUT_VENDOR)/firmware/wlan/prima/WCNSS_qcom_wlan_nv.bin
''')
common = root / 'device/motorola/msm8916-common/mainline.mk'
common.write_text('''$(call inherit-product, $(SRC_TARGET_DIR)/product/go_defaults.mk)
PRODUCT_SOONG_NAMESPACES += device/motorola/msm8916-common

PRODUCT_PACKAGES += \\
    android.hardware.composer.hwc3-service.drm \\
    android.hardware.graphics.allocator-service.minigbm \\
    mapper.minigbm \\
    gralloc.minigbm_msm \\
    audio.primary.mainline \\
    android.hardware.audio@2.0-service \\
    android.hardware.audio@2.0-impl \\
    android.hardware.audio.effect@2.0-impl \\
    audio.r_submix.default \\
    audio.usb.default \\
    android.hardware.bluetooth-service.default \\
    android.hardware.wifi-service \\
    android.hardware.wifi.supplicant-service \\
    android.hardware.wifi.hostapd-service \\
    android.hardware.light@2.0-service.msm8916

PRODUCT_COPY_FILES += \\
    device/motorola/msm8916-common/audio/audio_policy_configuration.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_policy_configuration.xml \\
    frameworks/av/services/audiopolicy/config/audio_policy_volumes.xml:$(TARGET_COPY_OUT_VENDOR)/etc/audio_policy_volumes.xml \\
    frameworks/av/services/audiopolicy/config/default_volume_tables.xml:$(TARGET_COPY_OUT_VENDOR)/etc/default_volume_tables.xml \\
    frameworks/av/services/audiopolicy/config/r_submix_audio_policy_configuration.xml:$(TARGET_COPY_OUT_VENDOR)/etc/r_submix_audio_policy_configuration.xml \\
    frameworks/av/services/audiopolicy/config/usb_audio_policy_configuration.xml:$(TARGET_COPY_OUT_VENDOR)/etc/usb_audio_policy_configuration.xml \\
    frameworks/native/data/etc/handheld_core_hardware.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/handheld_core_hardware.xml \\
    frameworks/native/data/etc/android.hardware.wifi.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.wifi.xml \\
    frameworks/native/data/etc/android.hardware.bluetooth.xml:$(TARGET_COPY_OUT_VENDOR)/etc/permissions/android.hardware.bluetooth.xml

PRODUCT_VENDOR_PROPERTIES += \\
    ro.hardware.audio=mainline \\
    ro.hardware.gralloc=minigbm_msm \\
    vendor.hwc.drm.device=/dev/dri/card1 \\
    vendor.minigbm.debug=nocompression
PRODUCT_SYSTEM_PROPERTIES += \\
    debug.mainline.allow_memfd=true \\
    ro.surface_flinger.default_composition_pixel_format=5
''')
# Prevent roomservice from reintroducing the downstream kernel dependency.
for path in ('device/motorola/osprey', 'device/motorola/msm8916-common'):
    (root / path / 'lineage.dependencies').write_text('[]\n')
(root / 'system/qcom/.find-ignore').touch()
print('Configured Android 16 mainline userspace; boot/kernel remain separate', flush=True)
