import csv, numpy as np
G=list(csv.DictReader(open('C:/strehl-scratch/impl/wt/qh-capture/experiments/quality-hunt-2026-12-18/qh-capture/n11/product-groups.tsv'),delimiter='\t'))
L=list(csv.DictReader(open('levels-product.tsv'),delimiter='\t'))
lv=np.array([0.5*(float(r['c1'])+float(r['c3'])) for r in L])
rows=[]
for i,g in enumerate(G):
    m=lv[4*i:4*i+4]
    rows.append((i,float(g['shutter']),float(g['t_intent']),float(g['watts']),float(g['volts']),m))
base=[r for r in rows if r[1]==8.0]
t0=base[0][2]
spread=np.array([100*(r[5].max()-r[5].min())/r[5].mean() for r in base])
print(f"base groups {len(base)}; member spread median {np.median(spread):.2f} %, p90 {np.percentile(spread,90):.2f}, max {spread.max():.2f}; over 2 %: {int((spread>2).sum())}")
rel=np.array([r[5]/r[5][0] for r in base]); print('member k / member 1, rms % by k', np.round(100*np.sqrt(((rel-1)**2).mean(0)),2))
w=np.array([r[3] for r in base]); v=np.array([r[4] for r in base])
print(f"watts {w.min():.1f}-{w.max():.1f}, volts {v.min():.1f}-{v.max():.1f}")
for r,s in zip(base,spread):
    if s>2: print(f"  group {r[0]:3d} t+{r[2]-t0:5.0f} s  {r[3]:.1f} W {r[4]:.1f} V  members {np.round(r[5]/r[5][0],3)}  spread {s:.1f} %")
# all groups incl. rungs: level per unit shutter -> lamp level per group (scene changes slowly between planes)
