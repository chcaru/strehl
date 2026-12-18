import csv, glob, json, numpy as np, os, sys
N='C:/strehl-scratch/impl/rig/caps/night11/'
out=[]
for f in sorted(glob.glob('levels-*.tsv')):
    name=f[len('levels-'):-4]
    if name in ('C8','product'): run = N+'C/stack-1797596038605-115392' if name=='C8' else N+'product/stack-1797591159745-115392'
    else:
        blk,st=name.split('-stack-') if '-stack-' in name else (None,None)
        run=N+blk+'/stack-'+st
    ev=[json.loads(l) for l in open(run+'/events.jsonl',encoding='utf-8') if l.strip()]
    buf=[e for e in ev if e['event']=='capture_buffered']
    L=list(csv.DictReader(open(f),delimiter='\t'))
    lv=np.array([0.5*(float(r['c1'])+float(r['c3'])) for r in L])
    for i,b in enumerate(buf):
        m=lv[4*i:4*i+4]
        if len(m)<4: continue
        d=b['data']; sh=d['exposure']['shutter']; lamp=d.get('lamp') or {}
        out.append((b['unix_ms']/1000, name[:12], sh, lamp.get('watts'), lamp.get('voltage'), 100*(m.max()-m.min())/m.mean(), m.mean()))
out.sort()
import collections
by=collections.defaultdict(list)
for t,name,sh,w,v,s,mm in out: by[name.split('-')[0] if not name.startswith('product') else 'product'].append((s,w))
for k,vv in by.items():
    s=np.array([x[0] for x in vv]); w=np.array([x[1] for x in vv if x[1]])
    print(f"{k:10s} groups {len(s):3d} spread median {np.median(s):.2f} % max {s.max():.2f} % over2 {int((s>2).sum())}  plug {w.min():.1f}-{w.max():.1f} W")
