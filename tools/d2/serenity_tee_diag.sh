#!/system/bin/sh
# UNTESTED. One-shot diagnostics 45s after boot, appended to /tmp/serenity_tee.log
LOG=/tmp/serenity_tee.log
sleep 45
{
echo "=== diag $(date)"
echo "--- procs"; ps -A 2>/dev/null | grep -E "tsupplicant|sprdstorage|keymint|gatekeeper|tee_rpc|keystore2|recovery" 
echo "--- trusty fd holders"
for p in /proc/[0-9]*; do ls -l $p/fd 2>/dev/null | grep -q trusty && echo "$p $(cat $p/comm)"; done
echo "--- dev perms"; ls -l /dev/trusty-ipc-dev0 /dev/mmcblk0rpmb 2>&1
echo "--- mounts"; grep -E "vendor_real|/vendor/firmware" /proc/mounts
echo "--- trusty-log0 (tail)"; (timeout 5 cat /dev/trusty-log0 2>&1 || cat /dev/trusty-log0 2>&1) | tail -40
echo "--- logcat"; logcat -d 2>/dev/null | grep -a -i -E "keymint|tsupplicant|trusty|keystore2|gatekeeper|fopen ta|Found Ta" | tail -40
echo "--- dmesg"; dmesg 2>/dev/null | grep -a -E "SERENITY_TEE|TSUPP|tam_load|trusty" | tail -40
echo "=== diag end"
} >> $LOG 2>&1
echo "<2>SERENITY_TEE diag written to /tmp/serenity_tee.log" > /dev/kmsg
