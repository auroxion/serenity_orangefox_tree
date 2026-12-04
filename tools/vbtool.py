"""Helpers for vendor_boot (header v4) images and newc cpio ramdisks. UNTESTED on devices beyond the author's.
fragment(img)  -> raw newc cpio of the RECOVERY (type 2) vendor ramdisk fragment
parse(raw)     -> list of [name, meta(13 ints), data]
write(ents)    -> raw newc cpio bytes
repack(...)    -> add the cpio as a recovery fragment to the stock vendor_boot (see repack_vendor_boot.py)"""
import struct,subprocess,tempfile,os,sys
import lz4.block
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

def repack(ents,stock,out):
    import hashlib
    with tempfile.TemporaryDirectory() as t:
        open(t+'/rd.cpio','wb').write(write(ents))
        subprocess.check_call([sys.executable,os.path.join(os.path.dirname(os.path.abspath(__file__)),'repack_vendor_boot.py'),stock,t+'/rd.cpio',out])
    print(out,hashlib.sha256(open(out,'rb').read()).hexdigest())
