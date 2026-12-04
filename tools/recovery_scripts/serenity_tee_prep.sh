#!/system/bin/sh
# UNTESTED. D2 boot prep: make the real vendor partition's TA firmware visible and fix TEE device permissions.
LOG=/tmp/serenity_tee.log
L() { echo "$*" >> $LOG; echo "<2>SERENITY_TEE $*" > /dev/kmsg; }
L "prep start $(date)"
# 1. wait for the real vendor partition (dynamic partition node)
i=0
while [ ! -e /dev/block/mapper/vendor_a ] && [ $i -lt 30 ]; do sleep 0.5; i=$((i+1)); done
L "vendor_a node present: $([ -e /dev/block/mapper/vendor_a ] && echo yes || echo NO) after $i waits"
mkdir -p /mnt/vendor_real /vendor/firmware
if ! grep -q " /mnt/vendor_real " /proc/mounts; then
  mount -o ro /dev/block/mapper/vendor_a /mnt/vendor_real 2>>$LOG
fi
L "mount vendor_a: $(grep ' /mnt/vendor_real ' /proc/mounts || echo FAILED)"
# 2. bind firmware dir to /vendor/firmware (kernel cmdline firmware_class.path also names it)
if [ -d /mnt/vendor_real/firmware ]; then
  mount --bind /mnt/vendor_real/firmware /vendor/firmware 2>>$LOG
  L "bind firmware: $(ls /vendor/firmware | wc -l) files, keymint.elf: $(ls -l /vendor/firmware/keymint.elf 2>&1)"
else
  L "ERROR: /mnt/vendor_real/firmware missing"
fi
# 3. report the real tsupplicant.conf (the TA path prefix lives there)
L "tsupplicant.conf: $(cat /mnt/vendor_real/etc/tsupplicant.conf 2>&1 | tr '\n' ' ')"
# 4. permissions, as stock ueventd.rc does (0660 system:system)
for n in /dev/trusty-ipc-dev0 /dev/mmcblk0rpmb /dev/rpmb0; do
  if [ -e $n ]; then chown system:system $n; chmod 660 $n; L "perm $(ls -l $n)"; else L "node missing: $n"; fi
done
L "prep done"
