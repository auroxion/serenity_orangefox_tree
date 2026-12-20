# OrangeFox for Redmi A5 (serenity, Unisoc UMS9230E)

UNTESTED outside the author's device (PixelOS A17, A17.0.4/5 firmware). Ships as a `vendor_boot` image (recovery fragment).
Flash to `vendor_boot_a` only. Keep your stock vendor_boot dump to restore. Nothing here is flashed for you.

No Xiaomi/Unisoc files are stored in this repo. The workflows and `tools/fetch_rom.sh` take them from the official ROM.

## Requirements
- Linux, Python 3, `pip install lz4`, the `lz4` tool
- For `tools/fetch_rom.sh`: sudo, `erofs-utils`, `android-sdk-libsparse-utils`, curl (about 6 GB download)
- For the Fox build: GitHub Actions (about 65 min) or an OrangeFox fox_14.1 source tree

## Build
1. Run the `build-fox` workflow (Actions). It downloads the ROM, builds Fox and uploads intermediates named `fox-INTERMEDIATE-do-not-flash-*` (do NOT flash those).
2. Run the `repack` workflow with that run id. It uploads `flash-vendor_boot` (tar.gz).

Local repack (never downloads; you supply the files):
```
tools/fetch_rom.sh --url <official ROM tgz> rom      # or --rom file.tgz; optional, gives stock vendor_boot, tsupplicant, overlay files
./build.sh --stock rom/vendor_boot.img --tsupplicant rom/tsupplicant --fox-img vendor_boot_fox_crypto.img -o out/vendor_boot_fox.img
./build.sh --help      # --fox-ramdisk, --overlay, --overlay-extra, --add-file, --no-keystore-patch, --no-vintf-fix, --no-fstab-split, --no-prodnv, --no-marks
```
If your stock vendor_boot is your own dump, pass that as `--stock` instead (the ROM's may differ in modules).

Applied by default: keystore2 binary patch (KeyMint hal_version 500), framework vintf fragments, libfstab recovery.fstab,
storage proxies (rpmb, ns, teens, prodnv), tsupplicant boot wiring and a health fix (AIDL IHealth undeclared so recovery uses HIDL health@2.1; battery % shows) and ro.boot.dynamic_partitions=true at early-init (Reboot > Fastboot enters userspace fastbootd). Decryption is untested here and has not succeeded on this device: on the 13 December run recovery stopped at the splash before /data was mounted, so no PIN has unlocked data yet. Treat every decryption path as unproven.

## Known bugs
- Flashlight: no sysfs node, not working
- MTP does not work (use adb)

## Credits
- **auroxion** - device tree, build system, CI and the recovery patches in this repo.
- **FarrizDesignPro** - device testing.
- **KSN2redawew** (github.com/KSN2redawew) - several fixes here came from his serenity device tree: the KeyMint OS-version resetprops used in `device/xiaomi/serenity/recovery/root/init.recovery.serenity.rc`, and the vold KeyStorage guard in `tools/patches/0004-vold-KeyStorage-upgraded-blob-guard.patch`.
- **rtyutechstudio** - `device/xiaomi/serenity/patch/graphics_drm.cpp`, the DRM/minui fix for this display, which reached us through that tree.
