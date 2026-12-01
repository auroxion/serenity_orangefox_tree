# Decryption and touch notes (UNTESTED, hypotheses marked)

Source: user's own pasted listings (Telegram 46030651..46030671) plus stock vendor_boot and vendor fstab.

## Known (from the paste)
- /vendor/bin/hw has android.hardware.gatekeeper-service.trusty (52272 B) and a nonsecure gatekeeper.
- /vendor/etc/init has android.hardware.gatekeeper-service.trusty.rc and android.hardware.security.keymint-service.unisoc.rust.trusty.rc.
- Running services: keystore2, gatekeeperd, vendor.keymint-unisoc, vendor.gatekeeper_default, vendor.sprd.hardware.trusty-service, vendor.trusty.mtdservice.
- Encryption: FBE v2 aes-256-xts:aes-256-cts + inline crypt, metadata encryption at /metadata/vold/metadata_encryption.

## Hypotheses (not verified, the keymint binary name was in the truncated part of the paste)
- keymint binary is under /vendor/bin/hw (name containing keymint, rust, trusty, unisoc).
- Recovery needs: keymint (unisoc rust trusty), gatekeeper trusty, the sprd trusty-service (tipc/TEE channel), storageproxy/rpmb server if the TEE storage depends on it, and their rc files + vintf fragments.
- Modules at recovery start: trusty.ko, rpmb.ko, ion_ipc_trusty.ko, sdhci_sprd.ko (+ cqhci, mmc_hsq, mmc_swcq). These are in stock modules.load.recovery already.

## Touch
Stock vendor_boot recovery list has no touch module. dlkm has focaltech_ft8057_spi_ts, novatek_nt36528a_spi_ts, omnivision_tcm_td4160_ts, hq_tp (+ possibly sprd touchscreen). The panel variant is unknown, so the recovery must insmod all candidates (insmod tolerates absent hardware, the right one binds) after hq_tp. Copy these .ko from /vendor_dlkm/lib/modules into recovery/root/lib/modules and append to the load list. Modules must match the kernel exactly (vermagic, signature); copy from this same device.


## v3: verified from vend.tar.gz (user's own dump)
- keymint: /vendor/bin/hw/android.hardware.security.keymint-unisoc.service.trusty (2.1 MB, Rust, statically linked: only needs libbinder_ndk, liblog, libc). Rc: `--dev /dev/trusty-ipc-dev0`, class early_hal, group system drmrpc, must not restart. Manifest: IKeyMintDevice v5, IRemotelyProvisionedComponent v3, secureclock, sharedsecret.
- gatekeeper: android.hardware.gatekeeper-service.trusty needs libgatekeeper, libtrusty, libhardware, libbase, libbinder_ndk, libcutils, libutils, android.hardware.gatekeeper-V1-ndk.
- TEE side: vendor.sprd.hardware.trusty-service (needs vendor.sprd.hardware.trusty-impl.so and libclang_rt.ubsan_standalone-aarch64-android.so, NOT in the dump), tee_rpc, rpmbserver (-r /dev/mmcblk0rpmb), sprdstorageproxyd (rpmb, ns, prodnv proxies, data in /data/vendor/sprd_ss).
- No keystore2 in dump (system partition). A recovery decrypt flow (libtwrpdec / vold) needs it or a replacement: TODO.
- Live props: ro.crypto.type=file, ro.crypto.metadata.enabled=true, first_api_level 35, slot _a.


## v4 (from vend2.tar.gz)
- keystore2 (2.5 MB) needs: libbinder_ndk, libcrypto, libhidlbase, libkm_compat_service, libselinux, libsqlite, libkeystore2_aaid, libkeystore2_apc_compat, libkeystore2_crypto, liblog, libc++. vold (1.07 MB) needs libbinder, android.system.keystore2-V6-ndk, libincfs, libsysutils, libf2fs_sparseblock, libext4_utils, libhardware(_legacy), libkeymint_support and more.
- Missing from the stock recovery ramdisk (files, not just names, still needed): android.system.keystore2-V6-ndk, libf2fs_sparseblock, libhardware, libhardware_legacy, libincfs, libkeystore2_aaid, libkeystore2_apc_compat, libkeystore2_crypto, libkm_compat_service, libsqlite, libsysutils. system_libs.txt only lists names. Their own transitive deps are unknown until the files arrive.
- Devnodes exist on the live phone: /dev/trusty-ipc-dev0 (506... major 472) and /dev/mmcblk0rpmb (506).
- trusty-impl.so is still not provided and not listed in vendor_libs.txt. trusty-service and mtd_trusty (needs libteec, libteecPlatform) are likely NOT needed for decrypt: not included in recovery rc. HYPOTHESIS.
- Decrypt method (recommended order): (a) keymint + gatekeeper + keystore2 daemon + OrangeFox's built-in FBE/metadata decrypt (needs servicemanager, vintf, no vold). (b) fallback: run stock vold via OrangeFox vold_decrypt. Both untested; (a) has fewer libs.
