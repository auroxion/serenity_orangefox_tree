#!/usr/bin/env bash
# Pull the files the build needs out of an official Xiaomi fastboot ROM (Redmi A5 serenity). Used by the GitHub Actions
# workflows; you can run it locally too. Needs: sudo (loop mount), erofs-utils, android-sdk-libsparse-utils, python3, curl.
# usage: tools/fetch_rom.sh (--url URL | --rom ROM.tgz) OUTDIR
# OUTDIR gets: blobs/ (paths from tools/blobs.list), tsupplicant, overlay/ (patched sprdstorageproxyd + Unisoc boot-service
# if found), vendor_boot.img (the ROM's stock vendor_boot).
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd)
URL=; ROM=
while [ $# -gt 1 ]; do case $1 in --url) URL=$2; shift 2;; --rom) ROM=$2; shift 2;; *) echo "bad arg $1"; exit 2;; esac; done
OUT=$(mkdir -p "$1" && cd "$1" && pwd); W=$OUT/.work; mkdir -p "$W"; cd "$W"
if [ -z "$ROM" ]; then [ -n "$URL" ] || { echo "need --url or --rom"; exit 2; }; curl -L --retry 5 -o rom.tgz "$URL"; ROM=$PWD/rom.tgz; fi
tar xzf "$ROM" --wildcards '*/images/super*' '*/images/vendor_boot.img'
IM=$(ls -d */images)
cp "$IM/vendor_boot.img" "$OUT/vendor_boot.img"
if [ -f "$IM/super.img" ]; then simg2img "$IM/super.img" super.raw || cp "$IM/super.img" super.raw; else cat "$IM"/super.img.* > super.raw; fi
rm -rf "$IM"; mkdir -p parts; python3 "$HERE/unpack_super.py" super.raw parts; rm -f super.raw
for p in vendor_a vendor_dlkm_a system_a system_ext_a product_a odm_a; do
  [ -f parts/$p.img ] || continue; mkdir -p m/$p; sudo mount -o loop,ro parts/$p.img m/$p
done
mkdir -p "$OUT/blobs"
while read -r f; do
  case $f in vendor_dlkm/*) src=m/vendor_dlkm_a/${f#vendor_dlkm/};; vendor/*) src=m/vendor_a/${f#vendor/};; *) continue;; esac
  mkdir -p "$OUT/blobs/$(dirname "$f")"; cp "$src" "$OUT/blobs/$f"
done < "$HERE/blobs.list"
cp m/vendor_a/bin/tsupplicant "$OUT/tsupplicant"
# touch firmware (same file goes to lib/odm/vendor firmware dirs of the recovery ramdisk)
FW=$(find m -name omnivision_ts_tianma_fw.img -type f 2>/dev/null | head -1 || true)
if [ -n "$FW" ]; then for d in lib odm vendor; do mkdir -p "$OUT/blobs/$d/firmware"; cp "$FW" "$OUT/blobs/$d/firmware/"; done; else echo "WARNING: touch firmware not found"; fi
# overlay: proxyd with DT_NEEDED libbase.so -> libbasx.so (one byte: 'e' -> 'x')
mkdir -p "$OUT/overlay/vendor/bin" "$OUT/overlay/system/bin/hw"
python3 "$HERE/patch_needed.py" "$OUT/blobs/vendor/bin/sprdstorageproxyd" "$OUT/overlay/vendor/bin/sprdstorageproxyd" libbase.so libbasx.so
B=$(sudo find m -name 'vendor.sprd.hardware.boot-service*' -type f 2>/dev/null | head -1 || true)
if [ -n "$B" ]; then sudo cp "$B" "$OUT/overlay/system/bin/hw/vendor.sprd.hardware.boot-service.default_recovery"; sudo chown "$(id -u):$(id -g)" "$OUT/overlay/system/bin/hw/"*; echo "found Unisoc boot-service at $B (NOT verified identical to the D7 one)"
else echo "WARNING: Unisoc boot-service not found in ROM; supply overlay/system/bin/hw/vendor.sprd.hardware.boot-service.default_recovery yourself"; fi
for p in m/*; do sudo umount "$p" || true; done
cd "$OUT"; sudo rm -rf "$W"
sha256sum tsupplicant vendor_boot.img
