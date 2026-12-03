#!/usr/bin/env python3
"""UNTESTED. Build bisect variants of the Fox recovery fragment without rebuilding Fox.
usage: variants.py stock_vendor_boot.img v18_crypto.img v21_crypto.img outdir
  bisect_A: v21 file set (terminfo, nano, modes, ...) but v18 service/lib set (no libbasx/libcutilx/patched hw binaries/proxyd patch)
  bisect_B: v18 file set + the v19+ lib fixes only (libbasx, libcutilx, patched proxyd, patched hw binaries)
Both get FOXMARK markers (kmsg level 2) appended to init.recovery.serenity.rc."""
import sys,os,struct,subprocess,tempfile,hashlib
import lz4.block
stock,i18,i21,out=sys.argv[1:5]
def fragment(path):
    d=open(path,'rb').read()
    pg=struct.unpack_from('<I',d,12)[0]
    o=28+2048+4+16
    hs=struct.unpack_from('<I',d,o)[0]
    r=lambda x:(x+pg-1)//pg*pg
    ent_off=r(hs)+r(struct.unpack_from('<I',d,24)[0])+r(struct.unpack_from('<I',d,o+4)[0])
    sz,off,typ=struct.unpack_from('<III',d,ent_off+108)
    assert typ==2,typ
    p=r(hs)+off
    assert d[p:p+4]==bytes.fromhex('02214c18')
    p+=4;raw=b''
    while True:
        n=struct.unpack_from('<I',d,p)[0]
        if n==0x184c2102 or n==0 or n>(9<<20):break
        raw+=lz4.block.decompress(d[p+4:p+4+n],uncompressed_size=8<<20);p+=4+n
    return raw
def parse(raw):
    ents=[];i=0
    while i<len(raw) and raw[i:i+6]==b'070701':
        f=[int(raw[i+6+8*k:i+14+8*k],16) for k in range(13)]
        fs,ns=f[6],f[11];name=raw[i+110:i+110+ns-1].decode();s=(i+110+ns+3)&~3
        if name=='TRAILER!!!':break
        ents.append([name,f,raw[s:s+fs]]);i=(s+fs+3)&~3
    return ents
def write(ents):
    o=bytearray();ino=900000
    def put(name,f,data):
        nonlocal o,ino
        nm=name.encode()+b'\0';ino+=1
        h='070701'+''.join('%08X'%x for x in [ino,f[1],f[2],f[3],f[4] if f[4] else 1,f[5],len(data),f[7],f[8],f[9],f[10],len(nm),0])
        o+=h.encode()+nm;o+=b'\0'*((-len(o))%4);o+=data;o+=b'\0'*((-len(o))%4)
    for e in ents:put(e[0],e[1],e[2])
    put('TRAILER!!!',[0,0,0,0,1,0,0,0,0,0,0,0,0],b'')
    return bytes(o)
MARK=b'''
# FOXMARK (UNTESTED): progress markers, kmsg level 2 so they reach the pstore console
on early-init
    write /dev/kmsg "<2>FOXMARK early-init"
on init
    write /dev/kmsg "<2>FOXMARK init"
on fs
    write /dev/kmsg "<2>FOXMARK fs"
on post-fs
    write /dev/kmsg "<2>FOXMARK post-fs"
on post-fs-data
    write /dev/kmsg "<2>FOXMARK post-fs-data"
on late-init
    write /dev/kmsg "<2>FOXMARK late-init"
on early-boot
    write /dev/kmsg "<2>FOXMARK early-boot"
on boot
    write /dev/kmsg "<2>FOXMARK boot"
on property:init.svc.recovery=running
    write /dev/kmsg "<2>FOXMARK recovery service running"
on property:init.svc.recovery=stopped
    write /dev/kmsg "<2>FOXMARK recovery service stopped"
on property:init.svc.adbd=running
    write /dev/kmsg "<2>FOXMARK adbd running"
'''
def idx(ents):return {e[0]:e for e in ents}
def fix_modes(ents):
    for e in ents:
        if e[1][1]&0o170000==0o100000 and ('/bin/' in e[0] or e[0].startswith('sbin/')) and e[1][1]&0o111!=0o111:
            e[1][1]=(e[1][1]&0o170000)|0o755
def addmark(ents):
    e=idx(ents)['init.recovery.serenity.rc'];e[2]=e[2]+MARK;e[1]=list(e[1])
def repack(ents,name):
    cpio=write(ents)
    with tempfile.TemporaryDirectory() as t:
        open(t+'/rd.cpio','wb').write(cpio)
        subprocess.check_call([sys.executable,os.path.join(os.path.dirname(__file__),'..','repack_vendor_boot.py'),stock,t+'/rd.cpio',out+'/'+name])
    h=hashlib.sha256(open(out+'/'+name,'rb').read()).hexdigest();print(name,h)
os.makedirs(out,exist_ok=True)
E18=parse(fragment(i18));E21=parse(fragment(i21))
P=['system/lib64/libbasx.so','system/lib64/libcutilx.so','system/bin/hw/android.hardware.boot-service.default_recovery','system/bin/hw/android.hardware.health-service.example_recovery','system/bin/hw/vendor.sprd.hardware.boot-service.default_recovery']
# A: v21 set, minus the lib fixes, proxyd back to v18
A=[list(e) for e in E21 if e[0] not in P]
idx(A)['vendor/bin/sprdstorageproxyd'][2]=idx(E18)['vendor/bin/sprdstorageproxyd'][2]
fix_modes(A);addmark(A);repack(A,'vendor_boot_fox_bisectA.img')
# B: v18 set plus lib fixes only
B=[list(e) for e in E18];ib=idx(B);i21=idx(E21)
for p in P:
    if p in ib: ib[p][2]=i21[p][2]
    else:
        e=list(i21[p]);B.append(e);ib[p]=e
ib['vendor/bin/sprdstorageproxyd'][2]=i21['vendor/bin/sprdstorageproxyd'][2]
# make sure parent dirs exist
for e in list(B):
    parts=e[0].split('/')[:-1];cur=''
    for q in parts:
        cur=cur+'/'+q if cur else q
        if cur not in ib:
            d=[cur,[0,0o040755,0,0,2,0,0,0,0,0,0,0,0],b''];B.append(d);ib[cur]=d
fix_modes(B);addmark(B);repack(B,'vendor_boot_fox_bisectB.img')

# ---- round 2 (UNTESTED): split A (known crash on device) into parts, removal-based
def keep(ents,drop):
    return [list(e) for e in ents if not drop(e[0])]
BULK=lambda n:n=='system/bin/bash' or n.startswith(('system/etc/nano','system/etc/terminfo','system/usr'))
EXTRA=lambda n:n in ('.','file_contexts','init.environ.rc')
# A1: A without bash/nano/terminfo/zoneinfo (keeps '.', file_contexts, init.environ.rc, mode/meta changes)
A1=keep(A,BULK);fix_modes(A1);repack(A1,'vendor_boot_fox_bisectA1.img')
# A2: A without '.', file_contexts, init.environ.rc (keeps bulk files and mode/meta changes)
A2=keep(A,EXTRA);fix_modes(A2);repack(A2,'vendor_boot_fox_bisectA2.img')
# A3: A without bulk and without the 3 extras (only mode/meta/ramdisk-list changes left)
A3=keep(A,lambda n:BULK(n) or EXTRA(n));fix_modes(A3);repack(A3,'vendor_boot_fox_bisectA3.img')
print('A1',len(A1),'A2',len(A2),'A3',len(A3))

# ---- round 3 (UNTESTED): v21-derived ramdisks are owned by uid/gid 1001 (runner user), v18 was 0:0. B (0:0 base) boots, all A (1001) crash.
def setown(ents,uid,gid):
    for e in ents:
        e[1]=list(e[1]);e[1][2]=uid;e[1][3]=gid
    return ents
# C1: bisectA with owner forced to 0:0
C1=setown([list(e) for e in A],0,0);repack(C1,'vendor_boot_fox_bisectC1.img')
# C2: full v21 file set (with lib fixes) with owner 0:0 (the real candidate)
C2=[list(e) for e in E21];fix_modes(C2);addmark(C2);setown(C2,0,0);repack(C2,'vendor_boot_fox_bisectC2.img')
# C0: reverse control: bisectB (boots) with owner forced to 1001:1001. Expected to crash if ownership is the cause.
C0=setown([list(e) for e in B],1001,1001);repack(C0,'vendor_boot_fox_bisectC0.img')
print('A files',len(A),'B files',len(B))
