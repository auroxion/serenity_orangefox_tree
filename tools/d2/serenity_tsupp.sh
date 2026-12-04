#!/system/bin/sh
# UNTESTED. Run stock tsupplicant against the conf from the user's own vendor partition, mirror its output to kmsg + log.
LOG=/tmp/serenity_tee.log
echo "<2>SERENITY_TEE tsupplicant launching" > /dev/kmsg
CONF=/mnt/vendor_real/etc/tsupplicant.conf
[ -f $CONF ] || CONF=/vendor/etc/tsupplicant.conf
echo "tsupplicant conf used: $CONF" >> $LOG
/vendor/bin/tsupplicant $CONF 2>&1 | while read l; do echo "TSUPP $l" >> $LOG; echo "<2>TSUPP $l" > /dev/kmsg; done
echo "<2>SERENITY_TEE tsupplicant exited" > /dev/kmsg
echo "tsupplicant exited $(date)" >> $LOG
