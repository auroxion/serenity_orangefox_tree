#!/system/bin/sh
# UNTESTED (D6). The ns (td) and teens storage proxies must serve the REAL /data, not the ramdisk's empty /data:
# D5 log: nsproxy opened /data/vendor/sprd_ss/0 on rootfs, Trusty logged "fs_init_from_super: clear requested, create empty",
# and Trusty gatekeeper then failed "GetSecureFailureRecord: opening storage TN session [-13]" -> every PIN fails.
# Wait until Fox has mounted /data and installed the system DE key, then (re)start both proxies.
LOG=/tmp/serenity_tee.log
echo "<2>SERENITY_TEE late: waiting for real /data" > /dev/kmsg
i=0
while [ $i -lt 240 ]; do
  if grep -q ' /data f2fs' /proc/mounts && [ -d /data/vendor/sprd_ss ]; then break; fi
  sleep 1; i=$((i+1))
done
echo "late: wait done after ${i}s; mounts: $(grep ' /data ' /proc/mounts)" >> $LOG
echo "<2>SERENITY_TEE late: data ready after ${i}s" > /dev/kmsg
mkdir -p /data/vendor/sprd_ss /data/vendor/sprd_tee_ss
chown system:system /data/vendor/sprd_tee_ss 2>/dev/null
chmod 0770 /data/vendor/sprd_tee_ss 2>/dev/null
ls -la /data/vendor/sprd_ss /data/vendor/sprd_tee_ss >> $LOG 2>&1
setprop ctl.start vendor.nsproxy_rec
setprop ctl.restart vendor.teensproxy
sleep 3
echo "late: proxies (re)started $(date)" >> $LOG
echo "<2>SERENITY_TEE late: proxies (re)started" > /dev/kmsg
