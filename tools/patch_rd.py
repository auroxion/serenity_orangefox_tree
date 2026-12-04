#!/usr/bin/env python3
"""UNTESTED. Rewrite a newc recovery ramdisk (raw or lz4-legacy): (1) overlay files from patch/rd_overlay (replace or add),
(2) lower vintf manifest version 9.0 -> 8.0 (recovery libvintf@8.0 rejects 9.0).
usage: patch_rd.py in.cpio overlay_dir out.cpio"""
import sys,os,subprocess,re
src,ov,out=sys.argv[1:4]
raw=open(src,'rb').read()
if raw[:4]==bytes.fromhex('02214c18'):
    raw=subprocess.run(['lz4','-dc',src],capture_output=True,check=True).stdout
assert raw[:6]==b'070701'
ents=[];i=0
while i<len(raw):
    f=[int(raw[i+6+8*k:i+14+8*k],16) for k in range(13)]
    fs,ns=f[6],f[11];name=raw[i+110:i+110+ns-1].decode();s=(i+110+ns+3)&~3
    ents.append([name,f,raw[s:s+fs]]);i=(s+fs+3)&~3
    if name=='TRAILER!!!':break
trailer=ents.pop()
idx={e[0]:e for e in ents}
def mkdirs(p):
    parts=p.split('/')[:-1];cur=''
    for q in parts:
        cur=cur+'/'+q if cur else q
        if cur not in idx:
            e=[cur,[0,0o040755,0,0,2,0,0,0,0,0,0,0,0],b''];ents.append(e);idx[cur]=e
n_rep=n_add=n_ver=0
for r,_,fl in os.walk(ov):
    for fn in fl:
        full=os.path.join(r,fn);rel=os.path.relpath(full,ov);data=open(full,'rb').read()
        if rel in idx: idx[rel][2]=data;n_rep+=1
        else:
            mkdirs(rel);ents.append([rel,[0,(0o100755 if "/bin/" in rel else 0o100644),0,0,1,0,len(data),0,0,0,0,0,0],data]);idx[rel]=ents[-1];n_add+=1
for e in ents:
    if re.search(r'etc/vintf/.*\.xml$',e[0]) and e[1][1]&0o170000==0o100000 and b'version="9.0"' in e[2]:
        e[2]=e[2].replace(b'<manifest version="9.0"',b'<manifest version="8.0"');n_ver+=1
n_mode=0
for e in ents:
    if e[1][1]&0o170000==0o100000 and ('/bin/' in e[0] or e[0].startswith('sbin/')) and e[1][1]&0o111!=0o111:
        e[1][1]=(e[1][1]&0o170000)|0o755;n_mode+=1
n_own=0
for e in ents:
    if e[1][2]!=0 or e[1][3]!=0:
        e[1][2]=0;e[1][3]=0;n_own+=1
print('mode fixed',n_mode,'owner forced to 0:0 on',n_own)
print('replaced',n_rep,'added',n_add,'vintf lowered',n_ver)
o=bytearray();ino=900000
def put(name,f,data):
    global o,ino
    nm=name.encode()+b'\0'
    ino+=1
    mode=f[1];h='070701'+''.join('%08X'%x for x in [ino,mode,f[2],f[3],f[4] if f[4] else 1,f[5],len(data),f[7],f[8],f[9],f[10],len(nm),0])
    o+=h.encode()+nm;o+=b'\0'*((-len(o))%4);o+=data;o+=b'\0'*((-len(o))%4)
for e in ents: put(e[0],e[1],e[2])
put('TRAILER!!!',[0,0,0,0,1,0,0,0,0,0,0,0,0],b'')
open(out,'wb').write(o)
