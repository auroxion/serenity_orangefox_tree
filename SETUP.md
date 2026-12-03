# Setup (UNTESTED draft, private repo)

1. Create a NEW PRIVATE GitHub repo. Keep it private: it will hold your vendor_boot image and proprietary vendor files.
2. Extract serenity_orangefox_tree_v6_UNTESTED.zip and put its contents at the repo root (you should see device/, .github/, repack_vendor_boot.py, stock/, blobs/).
3. Make the compressed stock image from your vendor_boot_a dump (the file must be exactly 104857600 bytes raw):
   gzip -9 -c vendor_boot_a.img > vendor_boot_a.img.gz
   (If your dump is vendor_boot.img from the earlier archive, it is the same file, just use that name.)
   Put it at exactly: stock/vendor_boot_a.img.gz  (about 33-35 MB, under GitHub's 100 MB limit; GitHub may warn above 50 MB only).
   Upload by git (`git add stock/vendor_boot_a.img.gz`) or the web UI "Add file".
4. First test: leave blobs/ empty (only its README). Do NOT enable use_blobs.
5. Actions tab -> build-orangefox-serenity -> Run workflow. Keep use_blobs unchecked. fox_branch default fox_14.1 is a guess.
6. If the run fails, send the failing step's log. If it succeeds, download the artifact vendor_boot_fox.img and follow TEST_PLAN.md (back up first, flash only vendor_boot_b).
7. Later, for decryption/touch: unzip serenity_blobs_PRIVATE.zip into blobs/ (you get blobs/vendor, blobs/system, blobs/vendor_dlkm), commit, and run the workflow with use_blobs checked. No token or URL is needed, the files are read from the repo.

## v7 notes
- First run failed with exit code 127 (command not found). Most likely cause: the `repo` tool was not on PATH when orangefox_sync.sh ran. v7 puts ~/bin on PATH and uses -x tracing so the failing command is visible. Also the OrangeFox branch input is now "14.1" (the sync script takes 14.1, not fox_14.1).
- IMPORTANT: check the repo is really PRIVATE. When the bot looked it showed as public. Make it private before adding vendor files.

## v8: log branch
The workflow copies a text-only log (first 300 + last 700 lines) to branch buildlogs, file logs/run-ID-attempt-N.txt, even when the build fails. The job asks for contents: write itself. Replace the files in the repo with v8 and run the workflow.

## v9
Fixes "Invalid lunch combo: twrp_serenity-eng": newer Android needs product-release-variant, e.g. twrp_serenity-bp2a-eng (Android 16, documented in OrangeFox sync README) or an ap* name for 14.x. The workflow now lists build/release/release_configs and tries bp2a, bp1a, ap4a, ap3a, ap2a, ap1a in turn. fox_branch default stays 14.1 (it synced fine in run #2); try 16.0 as a second option. v8 log export (branch buildlogs) is included.

## v10
Run 46757409886 built OrangeFox R12.0 14.1 fine but no recovery .img because TARGET_NO_RECOVERY was set without FOX_VENDOR_BOOT_RECOVERY, so INSTALLED_RECOVERYIMAGE_TARGET was empty and the repack step found no ramdisk. v10 sets FOX_VENDOR_BOOT_RECOVERY := 1 (OrangeFox wiki), takes vendor_ramdisk_recovery.cpio, and the repack now ADDS it as a second (recovery, type 2) fragment while keeping the stock platform fragment with its modules. Tested only for image layout, never booted.

v11: removed BOARD_INCLUDE_DTB_IN_BOOTIMG, FOX_VENDOR_BOOT_RECOVERY trailing comment, repack fallback builds cpio from recovery/root, unzip|grep no longer kills the step.

v12: BOARD_MKBOOTIMG_ARGS no longer passes --vendor_boot_ramdisk_type (mkbootimg rejected it); repack now takes obj/PACKAGING/vendor_ramdisk_fragments_intermediates/recovery.cpio.lz4 and only matches files.

v13: blobs/ now in repo (private); stock keystore2/vold NOT included (their libs are missing, Fox built-in keystore2 used); rc starts decrypt helpers unconditionally on boot after /dev/trusty-ipc-dev0 appears; more HAL libs requested; CRYPTO CHECK listing in workflow log. Run with use_blobs=true.

## v19 (UNTESTED)
- v18 bundle: sprdstorageproxyd, boot-service and health-service failed to link (stock A17 libbase Join overload, libcutils uevent_create_socket).
- Fox's own adbd/init need the OLD libbase, so libbase is not swapped globally. Stock libbase ships as libbasx.so (soname patched) and sprdstorageproxyd / boot-service binaries have DT_NEEDED libbase.so -> libbasx.so. Stock libcutils.so replaces Fox's.
- Offline ELF link check on merged stock+recovery tree is clean for the crypto image (except vendor.sprd.hardware.trusty-service, missing trusty-impl lib, not started).
- Dropped the rm of $P/recovery between variant builds (it left the crypto image without terminfo/nano).

## v21 (UNTESTED)
- v20 crashed before adb. Cause found offline: stock libcutils lacks android_memset16/32, which Fox's libminuitwrp.so (graphics, loaded by recovery) needs, so recovery cannot link.
- libcutils is no longer swapped globally. Stock libcutils ships as libcutilx.so (soname patched); only health-service example_recovery gets DT_NEEDED libcutils.so -> libcutilx.so.
- Everything else identical to v20.
