"""The dragonfly's foreign light, clump by clump: is it light that no plane near the sharp one has, or a membrane given back?   WIN=dragonfly python fly.py
For each of the five largest clumps of new foreign px: the sharp plane there by two ways, every plane's own light over the clump, today, Q1, Q3."""
import os; os.environ.setdefault('WIN','dragonfly'); os.environ.setdefault('NP','151')
import json, numpy as np, cv2, replay as r, blocks as b, evaluate as e
from scipy import ndimage as nd; from bench.detail import picture
z=e.get(); w=r.window(); X,Y=w.where(0,0); G=lambda q: b.Gs(np.ascontiguousarray(q).astype(np.float32),1.5); A=np.load(r.G/'out/my-rule.npy',mmap_mode='r'); V={'Q1':np.load(r.G/'lane/v-Q1.npy',mmap_mode='r'),'Q3':np.load(r.G/'lane/v-Q3.npy',mmap_mode='r')}
lim=np.maximum(1.2*z['top'],z['top']+3); skin=z['skin']; ga=G(A[...,1]); gv={n:G(v[...,1]) for n,v in V.items()}; fa=(ga>lim)&skin; fv=(gv['Q1']>lim)&skin; new=fv&~fa
print('foreign share: today %.3f, Q1 %.3f, Q3 %.3f'%tuple(100*((x>lim)[skin]).mean() for x in (ga,gv['Q1'],gv['Q3'])),'| new px',new.sum(),'gone',(fa&~fv).sum())
lab,n=nd.label(nd.binary_dilation(new,iterations=4)); s=nd.sum(new,lab,range(1,n+1)); o=np.argsort(-s)[:5]; C=[]
for i in o: m=(lab==i+1)&new; ys,xs=np.where(m); C.append(dict(m=m,box=(max(ys.min()-4,0),ys.max()+5,max(xs.min()-4,0),xs.max()+5),n=int(s[i])))
L=np.zeros((5,len(w.planes))); D=np.zeros_like(L); Lp=[[] for _ in C]
for q in range(len(w.planes)):
    v=np.ascontiguousarray(w.planes[q][...,1]); 
    for i,c in enumerate(C):
        a,bb,cc,d=c['box']; pad=16; cut=v[max(a-pad,0):bb+pad,max(cc-pad,0):d+pad]; oy,ox=a-max(a-pad,0),cc-max(cc-pad,0); g=b.Gs(cut,1.5)[oy:oy+bb-a,ox:ox+d-cc]; st=2/np.sqrt(.4)*np.sqrt(np.maximum(cut,0)+4.5); f=(b.Gs(st,1)-b.Gs(st,2))[oy:oy+bb-a,ox:ox+d-cc]; k=c['m'][a:bb,cc:d]; L[i,q]=np.median(g[k]); D[i,q]=(f[k]**2).mean(); Lp[i].append(g[k].astype('f4'))
out=[]
for i,c in enumerate(C):
    a,bb,cc,d=c['box']; k=c['m']; cy,cx=(a+bb)//2,(cc+d)//2; sh=int(D[i].argmax()); P=np.array(Lp[i]); pair=np.bincount(z['pair'][np.where(k)[0]//48,np.where(k)[1]//48]).argmax(); val={n:v for n,v in (('today',A),('Q1',V['Q1']),('Q3',V['Q3']))}
    gg=lambda im: b.Gs(np.ascontiguousarray(im[...,1]).astype('f4')[max(a-16,0):bb+16,max(cc-16,0):d+16],1.5)[a-max(a-16,0):a-max(a-16,0)+bb-a,cc-max(cc-16,0):cc-max(cc-16,0)+d-cc][k[a:bb,cc:d]]
    x={n:gg(v) for n,v in val.items()}; own=P[sh]; near=P[max(sh-8,0):sh+9].max(0); rng=P[max(sh-8,0):sh+9]
    print('clump %d at %d,%d, %d px, box %d x %d | most detail in plane %d (cell pair %d) | light, median: that plane %.0f, brightest of its 17 near %.0f, of the cell pair\'s 17 %.0f | today %.0f, Q1 %.0f, Q3 %.0f | too light against the sharp plane, median DN: today %+.0f, Q1 %+.0f, Q3 %+.0f | share over 1.2 x the brightest near the most-detail plane: Q1 %.2f today %.2f | nearest plane whose light reaches Q1\'s: %s'%(i+1,X+cx,Y+cy,c['n'],d-cc,bb-a,sh,pair,np.median(own),np.median(near),np.median(P[max(pair-8,0):pair+9].max(0)),*[np.median(x[q]) for q in ('today','Q1','Q3')],*[np.median(x[q]-own) for q in ('today','Q1','Q3')],(x['Q1']>np.maximum(1.2*near,near+3)).mean(),(x['today']>np.maximum(1.2*near,near+3)).mean(),min((abs(q-sh),q) for q in range(len(P)) if np.median(P[q])>=np.median(x['Q1']))if P.shape[0] and (np.median(P,1)>=np.median(x['Q1'])).any() else 'none'))
    print('    top five planes by detail:',[(int(q),round(float(D[i,q]),2),round(float(L[i,q]))) for q in np.argsort(-D[i])[:5]])
    h=48; y0,x0=np.clip(cy-h,0,A.shape[0]-2*h),np.clip(cx-h,0,A.shape[1]-2*h); T=np.array([2,1,1.6]); ims=[np.asarray(w.planes[sh])[y0:y0+2*h,x0:x0+2*h],np.asarray(w.planes[int(pair)])[y0:y0+2*h,x0:x0+2*h]]+[np.asarray(v[y0:y0+2*h,x0:x0+2*h]) for v in val.values()]; top=float(np.clip(4*np.median(ims[0][...,1]*1.),100,6000)); row=[]
    for im in ims: row+=[picture(im*T,0,top).repeat(4,0).repeat(4,1),np.full((8*h,6,3),90,np.uint8)]
    mk=np.zeros((2*h,2*h,3),np.uint8); mk[k[y0:y0+2*h,x0:x0+2*h]]=(255,80,80); row+=[mk.repeat(4,0).repeat(4,1)]; out+=[np.concatenate(row,1),np.full((6,sum(q.shape[1] for q in row),3),90,np.uint8)]
cv2.imwrite('../crops3/fly.png',np.concatenate(out,0)[...,::-1])
