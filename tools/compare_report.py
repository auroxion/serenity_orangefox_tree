#!/usr/bin/env python3
"""Build a diff report from two compare_builds.sh outputs. usage: compare_report.py A_DIR B_DIR OUT.md"""
import sys,os,glob,difflib,collections,re
A,B,OUT=sys.argv[1:4]; la,lb=os.path.basename(A.rstrip('/')),os.path.basename(B.rstrip('/'))
L=[]; p=L.append
def rd(f): return open(f,errors='replace').read().splitlines() if os.path.exists(f) else []
p(f'# Build comparison: {la} vs {lb}\n')
p('## Raw images (sha256, from the ROM tgz)')
ia=dict(reversed(l.split(None,1)) for l in rd(f'{A}/images_sha256.txt')); ib=dict(reversed(l.split(None,1)) for l in rd(f'{B}/images_sha256.txt'))
for k in sorted(set(ia)|set(ib)):
    s='SAME' if ia.get(k)==ib.get(k) else ('ONLY '+la if k not in ib else 'ONLY '+lb if k not in ia else 'DIFFERENT')
    p(f'- {k.strip()}: {s}')
p('\n## Logical partitions (from super)')
pa=dict(reversed(l.split(None,1)) for l in rd(f'{A}/parts_sha256.txt')); pb=dict(reversed(l.split(None,1)) for l in rd(f'{B}/parts_sha256.txt'))
for k in sorted(set(pa)|set(pb)): p(f'- {k.strip()}: '+('SAME' if pa.get(k)==pb.get(k) else 'DIFFERENT'))
def tsv(f): return {r.split('\t')[0]:r.split('\t')[1:] for r in rd(f) if r}
for fa in sorted(glob.glob(f'{A}/files_*.tsv')):
    part=os.path.basename(fa)[6:-4]; a=tsv(fa); b=tsv(f'{B}/files_{part}.tsv')
    add=[k for k in b if k not in a]; rem=[k for k in a if k not in b]; chg=[k for k in a if k in b and a[k][1:]!=b[k][1:] and a[k]!=b[k]]
    p(f'\n### {part}: {len(a)} vs {len(b)} files; removed {len(rem)}, added {len(add)}, changed {len(chg)}')
    byd=collections.Counter(os.path.dirname(k).split('/')[0]+'/'+('/'.join(os.path.dirname(k).split('/')[1:2])) for k in chg)
    p('changed by dir: '+', '.join(f'{d} {n}' for d,n in byd.most_common(15)))
    for t,l in (('removed',rem),('added',add)):
        for k in sorted(l)[:60]: p(f'- {t}: {k}')
    for k in sorted(chg)[:150]: p(f'- changed: {k} ({a[k][0]} -> {b[k][0]} bytes)')
    if len(chg)>150: p(f'- ... {len(chg)-150} more changed (see files_{part}.tsv)')
    # rc/prop/xml text diffs
    n=0
    for k in sorted(chg):
        if re.search(r'\.(rc|prop|xml)$|build\.prop|fstab|modules\.(load|dep|alias)',k):
            ta=rd(f'{A}/text/{part}/{k}'); tb=rd(f'{B}/text/{part}/{k}')
            if ta or tb:
                d=[l for l in difflib.unified_diff(ta,tb,la,lb,lineterm='',n=0) if not l.startswith(('---','+++','@@'))]
                if d and n<40:
                    n+=1; p(f'\n#### text diff {part}/{k}'); L.extend(['    '+x[:200] for x in d[:40]])
for fa in sorted(glob.glob(f'{A}/ko_*.tsv')):
    part=os.path.basename(fa)[3:-4]; a=tsv(fa); b=tsv(f'{B}/ko_{part}.tsv')
    vm=collections.Counter((a[k][0],b[k][0]) for k in a if k in b)
    ch=[k for k in a if k in b and a[k][1]!=b[k][1]]
    p(f'\n### modules in {part}: vermagic pairs {dict(vm)}; srcversion changed in {len(ch)}')
    for k in sorted(ch)[:80]: p(f'- {k}')
open(OUT,'w').write('\n'.join(L)+'\n'); print(len(L),'lines')
