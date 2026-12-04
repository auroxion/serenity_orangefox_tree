#!/usr/bin/env python3
"""UNTESTED on a device. ADD a RECOVERY vendor ramdisk fragment (type 2) to the stock vendor_boot (header v4)
and keep the stock platform fragment (it holds the 154 stock modules, fstab, init files) untouched.
usage: repack_vendor_boot.py stock_vendor_boot.img recovery_ramdisk.(cpio|lz4) out.img
The new fragment is stored lz4-legacy compressed. If the input is a raw newc cpio it is compressed here (needs `lz4`)."""
import struct,sys,subprocess,tempfile,os
src,rd,out=sys.argv[1:4]
d=open(src,'rb').read()
new=open(rd,'rb').read()
if new[:6]==b'070701':
    with tempfile.TemporaryDirectory() as t:
        open(t+'/in','wb').write(new)
        subprocess.check_call(['lz4','-l','-9','-f',t+'/in',t+'/out'])
        new=open(t+'/out','rb').read()
elif new[:4]!=bytes.fromhex('02214c18'):
    sys.exit('unknown ramdisk format, first bytes %r'%new[:8])
assert d[:8]==b'VNDRBOOT' and struct.unpack_from('<I',d,8)[0]==4
pg=struct.unpack_from('<I',d,12)[0]
vrs=struct.unpack_from('<I',d,24)[0]
off=28+2048+4+16
hs,dtbs,_=struct.unpack_from('<IIQ',d,off)
toff=off+16
trs,en,es,bcs=struct.unpack_from('<IIII',d,toff)
assert en==1 and es==108 and trs==108, (en,es,trs)
al=lambda x:(x+pg-1)//pg*pg
o_rd=al(hs); o_dtb=al(o_rd+vrs); o_tab=al(o_dtb+dtbs); o_bc=al(o_tab+trs)
hdr=bytearray(d[:hs]); stock_rd=d[o_rd:o_rd+vrs]; dtb=d[o_dtb:o_dtb+dtbs]
entry=bytearray(d[o_tab:o_tab+108]); bc=d[o_bc:o_bc+bcs]
# new entry: type 2 = RECOVERY, name "recovery", board id zeroed
e2=bytearray(108)
struct.pack_into('<III',e2,0,len(new),len(stock_rd),2)
e2[12:12+8]=b'recovery'
total=stock_rd+new
struct.pack_into('<I',hdr,24,len(total))
struct.pack_into('<IIII',hdr,toff,216,2,108,bcs)
pad=lambda b:b+b'\0'*(al(len(b))-len(b))
res=pad(bytes(hdr))+pad(total)+pad(dtb)+pad(bytes(entry)+bytes(e2))+pad(bc)
orig=len(d)
assert len(res)<=orig,('image too big for the partition',len(res),orig)
res+=b'\0'*(orig-len(res))
open(out,'wb').write(res)
print('written',out,len(res),'stock fragment',len(stock_rd),'new fragment',len(new))
