#!/usr/bin/env python3
"""UNTESTED. Replace the single platform ramdisk fragment in stock vendor_boot (header v4) with a new cpio.lz4.
usage: repack_vendor_boot.py stock_vendor_boot.img new_ramdisk.cpio.lz4 out.img
Keeps header, cmdline, DTB and bootconfig from stock. Updates ramdisk size and table entry only."""
import struct,sys
src,rd,out=sys.argv[1:4]
d=bytearray(open(src,'rb').read());new=open(rd,'rb').read()
assert d[:8]==b'VNDRBOOT' and struct.unpack_from('<I',d,8)[0]==4
pg=struct.unpack_from('<I',d,12)[0]
off=28+2048+4+16
hs,dtbs,_=struct.unpack_from('<IIQ',d,off);off+=16
trs,en,es,bcs=struct.unpack_from('<IIII',d,off)
assert en==1
al=lambda x:(x+pg-1)//pg*pg
vrs=struct.unpack_from('<I',d,24)[0]
o_rd=al(hs);o_dtb=al(o_rd+vrs)
tail=bytes(d[o_dtb:])  # dtb + table + bootconfig, page aligned
hdr=bytearray(d[:o_rd])
struct.pack_into('<I',hdr,24,len(new))
# table is in tail after dtb
t_off=al(dtbs)
tail=bytearray(tail)
sz,offs,typ=struct.unpack_from('<III',tail,t_off)
struct.pack_into('<I',tail,t_off,len(new))
res=bytes(hdr)+new+b'\0'*(al(len(new))-len(new))+bytes(tail)
open(out,'wb').write(res)
print('written',out,len(res))
