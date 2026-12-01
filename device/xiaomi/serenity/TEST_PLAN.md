# First-boot test plan (v4, UNTESTED). Goal order: boots at all -> adb/fastbootd -> touch -> decrypt. Stop at the first failure.

Before anything:
1. Backup (dd as root): vendor_boot_a, vendor_boot_b, boot_a, boot_b, init_boot_a, vbmeta_a, vbmeta_b, dtbo_a. Keep copies off the phone. Verify with sha256sum.
2. Confirm PixelOS boots normally on slot _a (it does today).
3. Know how to enter fastboot (buttons) and keep the stock vendor_boot_b image on the PC.

Test 1, boots without blobs (most important, no decrypt):
- Build the image WITHOUT private blobs first (workflow input blobs=none): this is only the OrangeFox ramdisk in the stock vendor_boot.
- fastboot flash vendor_boot_b out.img ; fastboot --set-active=b ; reboot recovery (hold the recovery key combo or `adb reboot recovery`).
- Expected pass: OrangeFox logo and menu. Fail: bootloops back to slot a, which Android's A/B rollback should do after failed boots. Then `fastboot --set-active=a`.
- If vbmeta blocks it, flash vbmeta with `--disable-verity --disable-verification` for slot b only after backing it up. State of verified boot props on the phone is spoofed, bootloader is unlocked (user confirmed).

Test 2, usb/adb/fastbootd: adb shell id ; adb reboot fastboot.
Test 3, touch: does the screen respond? If not, collect `dmesg | grep -i -E "tp|ts|touch"` and `lsmod`.
Test 4, decrypt, with blobs: rebuild with blobs, flash to _b. Collect `logcat`, `dmesg | grep -i trusty`, and `getprop | grep -i -E "crypto|keymint|keystore"`. If /data is empty or shows encrypted names, send the logs.
Rollback: `fastboot --set-active=a` always returns to the working PixelOS install. Never flash slot a until slot b works.
