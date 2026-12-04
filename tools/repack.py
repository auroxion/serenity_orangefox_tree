#!/usr/bin/env python3
"""UNTESTED beyond the author's device. Take the crypto OrangeFox vendor_boot (built by the build-fox workflow, already overlay-patched) and the
stock vendor_boot, apply the serenity fixes to the OrangeFox recovery ramdisk and write a flashable vendor_boot.

Inputs are files you give it, nothing is downloaded here:
  --stock      your own stock vendor_boot dump (exactly the partition size, 104857600 bytes)
  --fox-img    vendor_boot_fox_crypto.img from the build-fox workflow
  --tsupplicant  vendor/bin/tsupplicant from the official ROM (the TEE loader). Without it decryption cannot work.
Fixes (each can be switched off):
  keystore2   binary patch: accept KeyMint hal_version 500 (A17 TA) in OrangeFox's A14 keystore2
  vintf       system/etc/vintf/manifest fragments: type="device" -> type="framework"
  fstab       libfstab-format /etc/recovery.fstab (misc only) + TWRP-format /etc/twrp.fstab for OrangeFox
  prodnv      mount prodnv rw, start the prodnv storage proxy (second half of serenity_late.sh)
  health-fix  undeclare the AIDL IHealth (its stock service cannot link), start Fox's own HIDL health@2.1 service (battery level)
  dynprop     set ro.boot.dynamic_partitions=true at early-init so Reboot > Fastboot enters userspace fastbootd, not the bootloader
  marks       FOXMARK kmsg progress markers in init.recovery.serenity.rc
"""
import sys,os,argparse,subprocess,tempfile,hashlib
HERE=os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0,HERE)
from vbtool import fragment,parse,write,idx,fix_modes,addmark,repack
SCRIPTS=os.path.join(HERE,'recovery_scripts')

ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument('--stock',required=True); ap.add_argument('--fox-img',required=True)
ap.add_argument('--out',required=True,help='output vendor_boot image path')
ap.add_argument('--tsupplicant',help='path to the ROM vendor/bin/tsupplicant')
for n in ('keystore-patch','vintf-fix','fstab-split','prodnv','marks','health-fix','dynprop'):
    ap.add_argument('--no-'+n,action='store_true',help='skip this fix')
ap.add_argument('--add-file',action='append',default=[],metavar='RAMDISK_PATH=LOCAL_FILE',
                help='add or replace a file in the recovery ramdisk, e.g. system/etc/foo=./foo (repeatable)')
a=ap.parse_args()

D=[list(e) for e in parse(fragment(a.fox_img))]; fix_modes(D)
if not a.no_marks: addmark(D)
ix=idx(D)

def add(name,data,mode):
    if name in ix:
        e=ix[name]; e[2]=data; e[1]=list(e[1]); e[1][6]=len(data); e[1][1]=(e[1][1]&0o170000)|mode; return
    cur=''
    for q in name.split('/')[:-1]:
        cur=cur+'/'+q if cur else q
        if cur not in ix:
            d=[cur,[0,0o040755,0,0,2,0,0,0,0,0,0,0,0],b''];D.append(d);ix[cur]=d
    e=[name,[0,0o100000|mode,0,0,1,0,len(data),0,0,0,0,0,0],data];D.append(e);ix[name]=e

# init rc: drop Fox's own early proxy starts, append the serenity TEE block
rc=ix['init.recovery.serenity.rc']; t=rc[2].decode()
for l in ('    start vendor.rpmbproxy_rec\n','    start vendor.nsproxy_rec\n'):
    assert t.count(l)==1,'init.recovery.serenity.rc differs from the expected build: '+l
    t=t.replace(l,'')
tee=open(os.path.join(SCRIPTS,'serenity_tee.rc')).read()
scripts=['serenity_tee_prep.sh','serenity_tsupp.sh','serenity_tee_diag.sh']
scripts.append('serenity_late.sh')
t+=tee
if not a.no_health_fix: t+=open(os.path.join(SCRIPTS,'serenity_health.rc')).read()
if not a.no_dynprop: t+=open(os.path.join(SCRIPTS,'serenity_dynprop.rc')).read()
rc[2]=t.encode()
if a.tsupplicant:
    add('vendor/bin/tsupplicant',open(a.tsupplicant,'rb').read(),0o755)
else:
    print('WARNING: no --tsupplicant given, TA loading (decryption) will not work')
for n in scripts:
    data=open(os.path.join(SCRIPTS,n),'rb').read()
    if n=='serenity_late.sh' and a.no_prodnv:
        data=data[:data.index(b'# ---- D7')]
    add('system/bin/'+n,data,0o755)

if not a.no_keystore_patch:
    ks=ix['system/bin/keystore2']; OFF=0x12feac
    assert bytes(ks[2][OFF:OFF+4])==bytes.fromhex('ffb20471'),'keystore2 differs from the analysed binary: '+ks[2][OFF:OFF+4].hex()
    ks[2]=bytes(ks[2][:OFF])+bytes.fromhex('ffd20771')+bytes(ks[2][OFF+4:])
    print('keystore2 patched: hal_version 500 accepted via the 300 branch')
if not a.no_vintf_fix:
    n=0
    for e in D:
        if e[0].startswith('system/etc/vintf/manifest/') and e[0].endswith('.xml') and b'type="device"' in e[2]:
            x=e[2].replace(b'<manifest version="8.0" type="device">',b'<manifest version="1.0" type="framework">')
            assert b'type="device"' not in x,e[0]
            e[2]=x; e[1]=list(e[1]); e[1][6]=len(x); n+=1; print('vintf fragment -> framework:',e[0])
    assert n>=1,'no device-type vintf fragments found, binary layout changed'
if not a.no_fstab_split:
    rf=ix['system/etc/recovery.fstab']
    add('system/etc/twrp.fstab',bytes(rf[2]),0o644)
    add('system/etc/recovery.fstab',b'/dev/block/by-name/misc /misc emmc defaults defaults\n',0o644)
    print('twrp.fstab added, recovery.fstab now libfstab-format')
# Unisoc boot-service (IBootControl for vendor.sprd): the stock vendor_boot's own platform ramdisk carries it. Take it from there
# (nothing is stored in the repo) with DT_NEEDED libbase.so -> libbasx.so, the same one-byte patch the other overlay binaries use.
BS='system/bin/hw/vendor.sprd.hardware.boot-service.default_recovery'
if BS not in ix:
    import struct,lz4.block
    sd=open(a.stock,'rb').read(); pg=struct.unpack_from('<I',sd,12)[0]; q=pg+4; raw=b''
    assert sd[pg:pg+4]==bytes.fromhex('02214c18'),'stock platform ramdisk is not lz4-legacy'
    while q<len(sd):
        n=struct.unpack_from('<I',sd,q)[0]
        if n==0 or n>9<<20: break
        raw+=lz4.block.decompress(sd[q+4:q+4+n],uncompressed_size=8<<20); q+=4+n
    st=[e for e in parse(raw) if e[0]==BS]
    if st:
        b=bytes(st[0][2]); assert b.count(b'libbase.so\0')==1
        add(BS,b.replace(b'libbase.so\0',b'libbasx.so\0'),0o755); print('added',BS,'from stock vendor_boot')
    else: print('WARNING: Unisoc boot-service not in the stock vendor_boot either; supply it with --add-file')
if not a.no_health_fix:
    # recovery calls AServiceManager_isDeclared(IHealth/default) and, when it is declared, waits for the AIDL service forever
    # (the stock A17 AIDL health service cannot link against Fox's libbinder_ndk). Undeclare it and silence its service so
    # recovery falls back to the HIDL health@2.1 service that ships in the ramdisk and is started by serenity_health.rc.
    add('system/etc/vintf/manifest/android.hardware.health-service.example.xml',b'<manifest version="1.0" type="framework">\n</manifest>\n',0o644)
    add('system/etc/init/android.hardware.health-service.example_recovery.rc',b'# disabled by serenity repack (health-fix): AIDL health service cannot link in this recovery\n',0o644)
    print('health-fix: AIDL IHealth undeclared, stock AIDL health service rc emptied')
for spec in a.add_file:
    name,_,src=spec.partition('='); assert name and src,spec
    add(name,open(src,'rb').read(),0o755 if '/bin/' in name else 0o644); print('added',name)
for e in D:
    e[1]=list(e[1]); e[1][2]=0; e[1][3]=0
repack(D,a.stock,a.out)
print('entries',len(D))
