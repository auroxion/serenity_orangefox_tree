# UNTESTED draft, values taken from the user's stock vendor_boot (header v4, Android 17, sdk 37).
DEVICE_PATH := device/xiaomi/serenity
TARGET_ARCH := arm64
TARGET_ARCH_VARIANT := armv8-a
TARGET_CPU_ABI := arm64-v8a
TARGET_CPU_VARIANT := generic
TARGET_BOARD_PLATFORM := ums9230
TARGET_BOOTLOADER_BOARD_NAME := serenity
TARGET_NO_BOOTLOADER := true

# Generic GKI kernel lives in boot (v4, ramdisk size 0). Not built here.
BOARD_BOOT_HEADER_VERSION := 4
BOARD_VENDOR_BOOT_HEADER_VERSION := 4
BOARD_KERNEL_PAGESIZE := 4096
BOARD_KERNEL_BASE := 0x00000000
BOARD_KERNEL_OFFSET := 0x00008000
BOARD_RAMDISK_OFFSET := 0x05400000
BOARD_DTB_OFFSET := 0x01f00000
BOARD_KERNEL_CMDLINE := console=ttyS1,115200n8 bootconfig erofs.reserved_pages=64
BOARD_BOOTCONFIG := androidboot.hardware=serenity
TARGET_NO_KERNEL := true
# BOARD_INCLUDE_DTB_IN_BOOTIMG removed: vendorbootimage needed a dtb.img that does not exist (run 46764440999). The stock DTB is kept by the repack step.

# removed --vendor_boot_ramdisk_type PLATFORM: this tree mkbootimg rejects it (run 46769609128)
BOARD_MKBOOTIMG_ARGS += --header_version 4

# Recovery is in vendor_boot, there is no recovery partition
BOARD_USES_RECOVERY_AS_BOOT := false
BOARD_MOVE_RECOVERY_RESOURCES_TO_VENDOR_BOOT := true
BOARD_INCLUDE_RECOVERY_RAMDISK_IN_VENDOR_BOOT := true
TARGET_NO_RECOVERY := true
BOARD_RAMDISK_USE_LZ4 := true
BOARD_VENDOR_BOOTIMAGE_PARTITION_SIZE := 104857600

# A/B, virtual A/B, dynamic partitions (single super)
AB_OTA_UPDATER := true
AB_OTA_PARTITIONS := boot init_boot vendor_boot system system_ext vendor odm product vendor_dlkm system_dlkm
BOARD_SUPER_PARTITION_GROUPS := xiaomi_dynamic_partitions
# TODO: copy super size and group size from the Lineage tree / `lpdump` on the phone
BOARD_SUPER_PARTITION_SIZE := 0
BOARD_XIAOMI_DYNAMIC_PARTITIONS_SIZE := 0
BOARD_XIAOMI_DYNAMIC_PARTITIONS_PARTITION_LIST := system system_ext vendor odm product vendor_dlkm system_dlkm
BOARD_EROFS_PCLUSTER_SIZE := 262144
TARGET_COPY_OUT_VENDOR := vendor
BOARD_USERDATAIMAGE_FILE_SYSTEM_TYPE := f2fs
TARGET_USERIMAGES_USE_F2FS := true
TARGET_USERIMAGES_USE_EXT4 := true
TARGET_RECOVERY_FSTAB := $(DEVICE_PATH)/recovery.fstab

# Kernel modules from stock vendor_boot (display, usb, mmc, rpmb, trusty). 
# TODO: copy .ko files + modules.load.recovery from stock vendor_boot into recovery/root/lib/modules
BOARD_VENDOR_RAMDISK_RECOVERY_KERNEL_MODULES_LOAD := $(strip $(shell cat $(DEVICE_PATH)/modules.load.recovery 2>/dev/null))

# Recovery UI. TODO: confirm resolution from the display/DTB, not known yet.
TARGET_RECOVERY_PIXEL_FORMAT := RGBX_8888
TARGET_USERIMAGES_USE_F2FS := true
RECOVERY_SDCARD_ON_DATA := true
TW_THEME := portrait_hdpi
TW_EXTRA_LANGUAGES := true
TW_USE_TOOLBOX := true
TW_INCLUDE_FASTBOOTD := true
TW_NO_SCREEN_BLANK := true
TW_BRIGHTNESS_PATH := "/sys/class/backlight/sprd_backlight/brightness"
TW_MAX_BRIGHTNESS := 4095
TW_DEFAULT_BRIGHTNESS := 2048
# TODO: verify backlight node name on device
# Touch: recovery module list has NO touch driver. Touch drivers live in vendor_dlkm (see TOUCH_NOTES in DECRYPTION_NOTES.md)
TARGET_RECOVERY_DEVICE_MODULES += libsysutils libion libxml2 libhardware libbase libcutils libutils libbinder_ndk android.hardware.gatekeeper-V1-ndk android.hardware.security.keymint-V3-ndk android.hardware.security.keymint-V4-ndk android.hardware.security.secureclock-V1-ndk android.hardware.security.sharedsecret-V1-ndk

# Decryption (FBE v2 + metadata encryption, from stock fstab) - TODO, needs vendor keymint/gatekeeper
# v17: SERENITY_NOCRYPTO=1 (env, set by the workflow) builds the UI-first image: Fox does not wait on keystore2.
ifneq ($(SERENITY_NOCRYPTO),1)
TW_INCLUDE_CRYPTO := true
TW_INCLUDE_CRYPTO_FBE := true
TW_INCLUDE_FBE_METADATA_DECRYPT := true
endif
BOARD_USES_METADATA_PARTITION := true
# TODO(decrypt): vendor files from user's /vendor needed, see DECRYPTION_NOTES.md.
# Services seen running on the live system (user's getprop): keystore2, gatekeeperd,
# vendor.keymint-unisoc, vendor.gatekeeper_default (trusty), vendor.sprd.hardware.trusty-service,
# vendor.trusty.mtdservice. Hypothesis: recovery needs keymint-unisoc (rust trusty), gatekeeper trusty,
# sprd trusty-service, tipc/storageproxyd/rpmbserver pieces, plus modules trusty.ko, rpmb.ko, ion_ipc_trusty.ko.

# AVB: stock vbmeta chain. Flashing a modified vendor_boot needs verification disabled
BOARD_AVB_ENABLE := false
# fox
# verified: https://wiki.orangefox.tech/dev/build_vars (experimental, bootloop risk). No trailing comment on the next line (make keeps trailing spaces in the value).
FOX_VENDOR_BOOT_RECOVERY := 1
OF_USE_LZMA_COMPRESSION := 1
FOX_VARIANT := A17
OF_DISABLE_MIUI_SPECIFIC_FEATURES := 1
OF_USE_GREEN_LED := 0
OF_ENABLE_LPTOOLS := 1
OF_FL_PATH1 := /dev/null
OF_NO_TREBLE_COMPATIBILITY_CHECK := 1
OF_QUICK_BACKUP_LIST := /boot;/vendor_boot;/init_boot
OF_NO_SPLASH_CHANGE := 1
# UNTESTED DPI fix: portrait_hdpi is a 1080-wide theme. Panel 720x1640 -> equivalent theme height 1640*1080/720 = 2460.
# With 1640 the log showed width scale 0.6667 but height scale 0.9726 ((1640-45)/1640): non-uniform scaling = overlapping UI.
OF_SCREEN_H := 2460
TW_THEME := portrait_hdpi
# panel 720x1640 from live /proc/cmdline (lcd_size=720x1640)
# TODO: OF_SCREEN_H / OF_STATUS_H / OF_STATUS_INDENT_LEFT after real screen size is known

# v3: vendor blobs come from a PRIVATE blobs zip, not this tree. See proprietary-files.txt and README.
# Touch module load order (appended to modules.load.recovery): hq_tp, trusty_tui, sprd_touchscreen_ts, then the three IC drivers.

# v14 (UNTESTED): v13c recovery died at exec: 'library libsysutils.so not found: needed by main executable' (also needed by libtar.so).
TW_RECOVERY_ADDITIONAL_RELINK_LIBRARY_FILES += $(TARGET_OUT_SHARED_LIBRARIES)/libsysutils.so

# v15 (UNTESTED), flags from the working public serenity PBRP tree
ifneq ($(SERENITY_NOCRYPTO),1)
TW_USE_FSCRYPT_POLICY := 2
endif
TW_INCLUDE_RESETPROP := true
TW_INCLUDE_LIBRESETPROP := true
TWRP_INCLUDE_LOGCAT := true
TARGET_USES_LOGD := true
TWRP_EVENT_LOGGING := true
TW_INPUT_BLACKLIST := "hbtp_vm"
TW_RECOVERY_ADDITIONAL_RELINK_LIBRARY_FILES += $(TARGET_OUT_SHARED_LIBRARIES)/libgatekeeper.so
TW_Y_OFFSET := 0
TW_H_OFFSET := 0
