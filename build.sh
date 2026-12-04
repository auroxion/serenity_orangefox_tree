#!/usr/bin/env bash
# serenity OrangeFox vendor_boot builder (UNTESTED beyond the author's device). Offline: it never downloads anything.
# Get the inputs with tools/fetch_rom.sh (or supply your own files), then:
#
#   ./build.sh --stock vendor_boot_stock.img --tsupplicant tsupplicant --fox-ramdisk recovery.cpio --overlay-extra rom/overlay -o out.img
#   ./build.sh --stock vendor_boot_stock.img --tsupplicant tsupplicant --fox-img vendor_boot_fox_crypto.img -o out.img
#
# Inputs
#   --stock FILE           your stock vendor_boot (104857600 bytes; the partition dump or the ROM's vendor_boot.img)
#   --tsupplicant FILE     vendor/bin/tsupplicant from the ROM (TEE loader, needed for decryption)
#   --fox-ramdisk FILE     recovery ramdisk cpio from the OrangeFox build (build-fox workflow keeps it); the overlay is applied here
#   --fox-img FILE         alternative: vendor_boot_fox_crypto.img that already has the overlay applied (build-fox artifact)
#   --overlay DIR          ramdisk overlay (default: device/xiaomi/serenity/patch/rd_overlay)
#   --overlay-extra DIR    second overlay copied over it (proprietary/ROM-derived files, e.g. tools/fetch_rom.sh output overlay/)
#   --add-file PATH=FILE   put FILE at PATH in the ramdisk (repeatable)
# Patches (all on by default)
#   --no-keystore-patch  --no-vintf-fix  --no-fstab-split  --no-prodnv  --no-marks
# Output
#   -o FILE                output image (default out/vendor_boot_fox.img)
set -euo pipefail
HERE=$(cd "$(dirname "$0")" && pwd); T=$HERE/tools
STOCK=; TSUPP=; RD=; FIMG=; OV=$HERE/device/xiaomi/serenity/patch/rd_overlay; OVX=; OUT=$HERE/out/vendor_boot_fox.img; PASS=()
while [ $# -gt 0 ]; do case $1 in
  --stock) STOCK=$2; shift 2;; --tsupplicant) TSUPP=$2; shift 2;; --fox-ramdisk) RD=$2; shift 2;; --fox-img) FIMG=$2; shift 2;;
  --overlay) OV=$2; shift 2;; --overlay-extra) OVX=$2; shift 2;; -o) OUT=$2; shift 2;;
  --add-file) PASS+=(--add-file "$2"); shift 2;;
  --no-keystore-patch|--no-vintf-fix|--no-fstab-split|--no-prodnv|--no-marks|--no-health-fix|--no-dynprop) PASS+=("$1"); shift;;
  -h|--help) sed -n 2,26p "$0"; exit 0;; *) echo "unknown option $1"; exit 2;; esac; done
[ -f "$STOCK" ] || { echo "need --stock"; exit 2; }
[ -n "$RD$FIMG" ] || { echo "need --fox-ramdisk or --fox-img"; exit 2; }
[ -z "$TSUPP" ] || PASS+=(--tsupplicant "$TSUPP")
python3 -c 'import lz4' 2>/dev/null || { echo "pip install lz4"; exit 1; }
command -v lz4 >/dev/null || { echo "install the lz4 tool"; exit 1; }
mkdir -p "$(dirname "$OUT")"; TMP=$(mktemp -d); trap 'rm -rf "$TMP"' EXIT
if [ -n "$RD" ]; then
  cp -r "$OV" "$TMP/ov"; [ -z "$OVX" ] || cp -r "$OVX"/. "$TMP/ov"/
  python3 "$T/patch_rd.py" "$RD" "$TMP/ov" "$TMP/rd.cpio"
  python3 "$T/repack_vendor_boot.py" "$STOCK" "$TMP/rd.cpio" "$TMP/fox.img"; FIMG=$TMP/fox.img
fi
python3 "$T/repack.py" --stock "$STOCK" --fox-img "$FIMG" --out "$OUT" "${PASS[@]}"
sha256sum "$OUT"
