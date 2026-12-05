#!/usr/bin/env bash
# UNTESTED. Lists every image and every file (path, size, sha256) of one official ROM tgz, for diffing two builds.
# Nothing is stored in the repo; output stays in the workflow artifact. usage: compare_builds.sh LABEL URL OUTDIR
set -uo pipefail
LABEL=$1; URL=$2; OUT=$(mkdir -p "$3" && cd "$3" && pwd); HERE=$(cd "$(dirname "$0")" && pwd)
W=/mnt/work_$LABEL; sudo mkdir -p $W; sudo chown $USER $W; cd $W
mkdir -p "$OUT/$LABEL"
curl -sL --retry 5 "$URL" | tar xz --wildcards '*/images/*' 2>"$OUT/$LABEL/tar.err"
IM=$(ls -d */images)
ls -l "$IM" > "$OUT/$LABEL/images_ls.txt"
( cd "$IM"; sha256sum * ) > "$OUT/$LABEL/images_sha256.txt"
# small partitions kept for structural diffs
for f in vendor_boot boot dtbo init_boot; do [ -f "$IM/$f.img" ] && cp "$IM/$f.img" "$OUT/$LABEL/raw_$f.img"; done
for f in "$IM"/vbmeta*.img; do [ -f "$f" ] && cp "$f" "$OUT/$LABEL/raw_$(basename $f)"; done
if [ -f "$IM/super.img" ]; then simg2img "$IM/super.img" super.raw || cp "$IM/super.img" super.raw; else cat "$IM"/super.img.* > super.raw; fi
rm -rf "$IM"
mkdir -p parts; python3 "$HERE/unpack_super.py" super.raw parts; rm -f super.raw
ls -l parts > "$OUT/$LABEL/parts_ls.txt"
( cd parts; sha256sum * ) > "$OUT/$LABEL/parts_sha256.txt"
for img in parts/*_a.img; do
  p=$(basename $img .img); p=${p%_a}; mkdir -p m/$p
  if sudo mount -o loop,ro "$img" m/$p 2>>"$OUT/$LABEL/mount.err"; then
    ( cd m/$p; sudo find . -type f -printf '%P\t%s\t' -exec sha256sum {} \; | awk -F'\t' '{split($3,a," "); print $1"\t"$2"\t"a[1]}' | sort ) > "$OUT/$LABEL/files_$p.tsv"
    # text files worth reading: props, rc, vintf, selinux version, module lists
    mkdir -p "$OUT/$LABEL/text/$p"
    ( cd m/$p; sudo find . -type f \( -name '*.prop' -o -name 'build.prop' -o -name '*.rc' -o -name 'modules.*' -o -name '*.xml' -o -name 'fstab*' -o -name '*version*' \) -size -2M -print0 | sudo xargs -0 -I{} cp --parents {} "$OUT/$LABEL/text/$p/" 2>/dev/null )
    # kernel module vermagic/srcversion
    ( cd m/$p; sudo find . -name '*.ko' -type f -print0 | sudo xargs -0 -n1 sh -c 'v=$(strings -a "$0" | grep -m1 "^vermagic="); s=$(strings -a "$0" | grep -m1 "^srcversion="); printf "%s\t%s\t%s\n" "$0" "$v" "$s"' | sort ) > "$OUT/$LABEL/ko_$p.tsv" 2>/dev/null
    sudo umount m/$p
  else echo "mount failed $p" >> "$OUT/$LABEL/mount.err"; fi
done
sudo chown -R $USER "$OUT/$LABEL"
echo done $LABEL
