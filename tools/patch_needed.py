#!/usr/bin/env python3
"""Rewrite one DT_NEEDED name in an ELF by an equal-length string. usage: patch_needed.py in out OLD NEW"""
import sys
i,o,old,new=sys.argv[1:5]
assert len(old)==len(new)
d=open(i,'rb').read(); k=d.count(old.encode()+b'\0')
assert k==1,'expected exactly one %s string, found %d'%(old,k)
open(o,'wb').write(d.replace(old.encode()+b'\0',new.encode()+b'\0')); print('patched',old,'->',new)
