#!/usr/bin/env python3
"""Split a raw super image into logical partition images. usage: unpack_super.py super.raw outdir"""
import struct,sys
d=open(sys.argv[1],'rb')
d.seek(4096); g=d.read(52); assert struct.unpack_from('<I',g,0)[0]==0x616c4467, 'geometry magic'
maxsz,slots=struct.unpack_from('<II',g,40)[0],struct.unpack_from('<I',g,44)[0]
d.seek(12288); h=d.read(256)
assert struct.unpack_from('<I',h,0)[0]==0x414c5030,'metadata magic'
hs=struct.unpack_from('<I',h,8)[0]
ts=struct.unpack_from('<I',h,44)[0]
tabs=struct.unpack_from('<12I',h,80)
(po,pn,pe),(eo,en,ee),(go,gn,ge),(bo,bn,be)=[tabs[i:i+3] for i in (0,3,6,9)]
d.seek(12288+hs); T=d.read(ts)
ext=[struct.unpack_from('<QIQI',T,eo+i*ee) for i in range(en)]
for i in range(pn):
    nm,att,fe,ne,gi=struct.unpack_from('<36sIIII',T,po+i*pe)
    nm=nm.split(b'\0')[0].decode()
    tot=sum(ext[fe+k][0] for k in range(ne))*512
    print(nm,att,ne,tot)
    if nm in ('vendor_a','vendor','vendor_dlkm_a','vendor_dlkm','system_a','system_ext_a','product_a','odm_a'):
        with open(sys.argv[2]+'/%s.img'%nm,'wb') as o:
            for k in range(ne):
                ns,tt,td,_=ext[fe+k]
                assert tt==0
                d.seek(td*512); o.write(d.read(ns*512))
