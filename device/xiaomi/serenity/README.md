# Redmi A5 (serenity) OrangeFox tree v4: UNTESTED DRAFT

NO vendor blobs in this zip. proprietary-files.txt lists what to copy from blobs_PRIVATE.zip (the user's own dump) into recovery/root/ (vendor/bin, vendor/lib64, vendor/etc, and vendor_dlkm modules into recovery/root/lib/modules). Keep that in a PRIVATE repo: they are Unisoc/Xiaomi proprietary files, redistributing them publicly may breach their license.

See DECRYPTION_NOTES.md. Everything is untested and several parts are hypotheses (marked).
Safety: back up vendor_boot_a/_b and boot, flash only the inactive slot, keep stock ready.
See TEST_PLAN.md for the first-boot order.
