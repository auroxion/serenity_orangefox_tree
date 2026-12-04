#!/usr/bin/env python3
"""UNTESTED. D2 = C2 (v21 file set, owner 0:0, lib fixes, FOXMARK) + tsupplicant wired into boot with real-vendor firmware bind.
usage: d2.py stock_vendor_boot.img v18_crypto.img v21_crypto.img outdir"""
import sys,os
HERE=os.path.dirname(os.path.abspath(__file__))
src=open(os.path.join(HERE,'variants.py')).read().split('os.makedirs(out')[0]
exec(compile(src,'variants_head','exec'))
os.makedirs(out,exist_ok=True)
E21=parse(fragment(i21))
D=[list(e) for e in E21]; fix_modes(D); addmark(D)
ix=idx(D)
rc=ix['init.recovery.serenity.rc']
t=rc[2].decode()
for l in ('    start vendor.rpmbproxy_rec\n','    start vendor.nsproxy_rec\n'):
    assert t.count(l)==1,l
    t=t.replace(l,'')
t+=open(os.path.join(HERE,'d2','d2.rc')).read()
rc[2]=t.encode()
def add(name,data,mode):
    if name in ix:
        ix[name][2]=data; ix[name][1]=list(ix[name][1]); ix[name][1][6]=len(data); ix[name][1][1]=(ix[name][1][1]&0o170000)|mode; return
    parts=name.split('/')[:-1];cur=''
    for q in parts:
        cur=cur+'/'+q if cur else q
        if cur not in ix:
            d=[cur,[0,0o040755,0,0,2,0,0,0,0,0,0,0,0],b''];D.append(d);ix[cur]=d
    e=[name,[0,0o100000|mode,0,0,1,0,len(data),0,0,0,0,0,0],data];D.append(e);ix[name]=e
add('vendor/bin/tsupplicant',open(os.environ['D2_TSUPP'],'rb').read(),0o755)
for n in ('serenity_tee_prep.sh','serenity_tsupp.sh','serenity_tee_diag.sh','serenity_late.sh'):
    add('system/bin/'+n,open(os.path.join(HERE,'d2',n),'rb').read(),0o755)

# D3 patch (UNTESTED): Fox's A14-era keystore2 only knows KeyMint hal_version 100/200/300; the A17 vendor TA reports 500
# (keystore2 log: "unexpected hal_version Some(500) ... HARDWARE_TYPE_UNAVAILABLE"). Make the 300 branch accept 500:
# file offset 0x12feac: cmp w23,#0x12c (0x7104b2ff) -> cmp w23,#0x1f4 (0x7107d2ff).
ks=ix['system/bin/keystore2']
OFF=0x12feac
assert bytes(ks[2][OFF:OFF+4])==bytes.fromhex('ffb20471'),'keystore2 differs from the analysed binary: '+ks[2][OFF:OFF+4].hex()
ks[2]=bytes(ks[2][:OFF])+bytes.fromhex('ffd20771')+bytes(ks[2][OFF+4:])
print('keystore2 patched: hal_version 500 accepted via the 300 branch')

# D4 patch (UNTESTED): servicemanager/hwservicemanager fail to parse the FRAMEWORK manifest because three fragments under
# system/etc/vintf/manifest/ are type="device" ("Cannot add a device manifest to a framework manifest"), so keystore2 cannot
# register ("Could not find android.system.keystore2.IKeystoreService/default in the VINTF manifest"). Make them framework fragments.
nfix=0
for e in D:
    if e[0].startswith('system/etc/vintf/manifest/') and e[0].endswith('.xml') and b'type="device"' in e[2]:
        t=e[2].replace(b'<manifest version="8.0" type="device">',b'<manifest version="1.0" type="framework">')
        assert b'type="device"' not in t,e[0]
        e[2]=t; e[1]=list(e[1]); e[1][6]=len(t); nfix+=1; print('vintf fragment -> framework:',e[0])
assert nfix>=1,'no device-type fragments found, binary layout changed'
# D5 patch (UNTESTED): android.hardware.boot-service.default_recovery (IBootControl) aborts: libfstab reads /etc/recovery.fstab and
# wants 5 fields (src mnt type mnt_flags fs_mgr_flags), Fox's file is TWRP style (4 fields) -> "expected 5 fields, got 4",
# so IBootControl never registers and recovery blocks forever ("Waited one second for android.hardware.boot.IBootControl/default").
# Fox reads /etc/twrp.fstab first (string present in the recovery binary), so move the TWRP-style file there and give libfstab a valid one.
rf=ix['system/etc/recovery.fstab']
add('system/etc/twrp.fstab',bytes(rf[2]),0o644)
aosp=b'/dev/block/by-name/misc /misc emmc defaults defaults\n'
add('system/etc/recovery.fstab',aosp,0o644)
print('twrp.fstab added, recovery.fstab now libfstab-format')
# owner 0:0 on everything
for e in D:
    e[1]=list(e[1]);e[1][2]=0;e[1][3]=0
repack(D,'vendor_boot_fox_D6.img')
print('D2 entries',len(D))
