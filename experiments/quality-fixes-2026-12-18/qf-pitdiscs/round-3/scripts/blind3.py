"""Sixteen places by lot over both windows (and the planted one for the made hairs), today against the form. Sides and order by lot. The key goes to run/blind3-key.json and is not printed.
python blind3.py <form>      (the reviewer's myblind.py, its picture and its 4 x by doubling; other kinds of place)"""
import sys, json, secrets, numpy as np, cv2
import replay as r, blocks as b, ring12
from bench.detail import picture
FORM=sys.argv[1]; R=secrets.SystemRandom(); H=r.HOME/'run'; LANE=r.pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-pitdiscs\experiments\quality-fixes-2026-12-18\qf-pitdiscs'); REV=r.pathlib.Path(r'C:\strehl-scratch\impl\wt\qf-review-pitdiscs\experiments\quality-fixes-2026-12-18\reviews\qf-pitdiscs')
seen={'dragonfly':[],'beetle':[(4950,3580),(4587,3810),(4590,3805),(4965,3590),(3960,3608),(4980,3700),(4284,3676),(4044,3820),(4140,4180)],'scarab':[(4197,5024),(3687,5367),(3877,5822),(3902,4863),(3980,4720),(4196,4624),(4652,5224),(4340,4720),(4220,5224),(4532,4384),(4220,4552),(4508,4576),(4133,4517),(3924,5031),(4027,5554),(4063,4596)]}
for f in (LANE/'blind-key.json',LANE/'round-2/blind-key.json',REV/'my-blind-key.json'):
    k=json.load(open(f)); k=k if isinstance(k,list) else list(k.values())
    for e in k:
        if isinstance(e,dict) and 'x' in e and e.get('window')!='planted': seen[e.get('window','beetle')].append((e['x'],e['y']))
rows=[]
def add(W,G,kind,x,y,a,x0,y0):
    sl=np.s_[y-y0-64:y-y0+64,x-x0-64:x-x0+64]; o=['today',FORM]; R.shuffle(o); rows.append((dict(window=W,kind=kind,x=x,y=y,left=o[0],right=o[1]),[np.asarray(a[k][sl])*np.array([2,1,1.6]) for k in o],float(np.clip(5*np.median(a['today'][sl][...,1]),150,6000))))
for W in ('beetle','scarab','dragonfly'):
    r.W=W; w=r.window(); x0,y0=w.where(0,0); G=H/W/'out'; q=np.load(G/'blocks.npz'); a={'today':np.load(G/'my-rule.npy',mmap_mode='r'),FORM:np.load(G/f'v-{FORM}.npy',mmap_mode='r')}; r.G=H/W; ring12.A=np.load(G/'my-rule.npy')
    s,al=b.judge(np.asarray(a['today'])); ok=b.usable(q); good=(s>=.5)&(al>=.5); lit=b.cut((np.asarray(a['today'][...,1])>3000).astype(np.float32)); z=np.load(H/W/'engine-rule.npz')['winner']; same=b.cut((np.abs(z[0].astype(int)-z[4].astype(int))<=5).astype(np.float32))
    gr=b.cut(ring12.ground()[0].astype(np.float32)); C={'pit':(ok&~good&(q['clamp']>.5),1),'flat floor without a far winner':(ok&~good&(same>.8),1),'glint':(ok&(lit>.1)&(lit<.5),1 if W=='beetle' else 3),'good skin':(ok&good&(lit<.05),1),'ground':(gr>.9,1)}
    if W=='beetle': C={k:C[k] for k in ('pit','glint','ground')}
    if W=='scarab': C={k:C[k] for k in ('pit','glint','ground')}; C['glint']=(C['glint'][0],2)
    if W=='dragonfly': C={'flat place':(ok&~good&(q['clamp']>.5),3),'vein or good skin':(ok&good,2),'ground':C['ground'],'glint':(C['glint'][0],1)}
    C={k:([tuple(int(v) for v in t) for t in np.argwhere(m)],n) for k,(m,n) in C.items()}; C|={} if W=='dragonfly' else {'real hair':([(p[0]//24,p[1]//24) for p in json.load(open(G/'things.json'))],1)}; used=list(seen[W]); E=684 if W=='dragonfly' else 64
    for kind,(c,n) in C.items():
        R.shuffle(c); got=0
        for i,j in c:
            x,y=x0+j*24+12,y0+i*24+12
            if got<n and all(np.hypot(x-u,y-v)>100 for u,v in used) and E<=x-x0<w.shape[1]-E and E<=y-y0<w.shape[0]-E: used.append((x,y)); add(W,G,kind,x,y,a,x0,y0); got+=1
        print(W,kind,'to draw from',len(c),'drawn',got)
G=H/'planted/out'; P=[x for x in json.load(open(H/'plant.json')) if x['kind']=='hair']; a={'today':np.load(G/'my-rule.npy',mmap_mode='r'),FORM:np.load(G/f'v-{FORM}.npy',mmap_mode='r')}
for x in R.sample(P,1): i,j=x['floor']; add('planted',G,'made hair',int(j),int(i),a,0,0)
R.shuffle(rows); print(len(rows),'rows'); out=[]; key=[]
for n,(k,p,top) in enumerate(rows,1):
    i=[picture(v,0,top) for v in p]; line=lambda wd:np.full((512,wd,3),90,np.uint8); nat=line(264); nat[192:320,:128],nat[192:320,136:]=i; big=[v.repeat(4,0).repeat(4,1) for v in i]; row=np.concatenate([line(60),nat,line(12),big[0],line(8),big[1]],1).copy(); cv2.putText(row,str(n),(6,270),0,1.2,(255,255,255),2); out+=[row,np.full((8,row.shape[1],3),90,np.uint8)]; key.append({'row':n}|k)
for k in range(0,len(rows),4): cv2.imwrite(str(H/f'blind3-{k//4+1}.png'),np.concatenate(out[2*k:2*k+8],0)[...,::-1])
json.dump(key,open(H/'blind3-key.json','w'),indent=1)
