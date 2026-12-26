"""Claim 1 by this review's own arithmetic (OpenCV's pyramid, not the bench's replay): at a glint's core, finest size, what each plane counts for over its own noise, with round 1's join; and the same when every plane is held against the long exposure's noise.
    python -B claim1.py"""
import cv2
from mine import *
from win import *
guard()
R='G:/strehl-work/qf-review-joinblack/'; T=np.load(R+'r2/tops.npz'); P=T['P']; low=np.flatnonzero(T['t_mend']<.9*T['t_today'])
r=np.random.default_rng(12); xy=lambda k:(int(3584+P[k,0]),int(3916+2*w-1-P[k,1]))
def near(x,y): return int(np.hypot(P[:,0]-(x-3584),P[:,1]-(2*w-1-(y-3916))).argmin())
pick=[near(4263,5029),near(3983,4508)]+[int(k) for k in r.choice(low,6,replace=False)]; pick=list(dict.fromkeys(pick))[:6]
def raw(fr,f):
    out=[]
    for at,listed,_ in (fr['blocks'][1],fr['blocks'][2],fr['blocks'][12]):
        f.seek(at)
        if listed>N: v=np.frombuffer(f.read(4*N),'<f4')
        else:
            b=f.read(2*N+8*listed); v=np.frombuffer(b,'<u2',N).astype('<f4'); v[np.frombuffer(b,'<u4',listed,2*N)]=np.frombuffer(b,'<f4',listed,2*N+4*listed)
        out.append(v.reshape(h,w))
    return .5*(out[0]+out[1]),out[2]
own=lambda l:.5*(READ2+GAIN*np.maximum(l,0))
F_={k:np.fromfile(F[k]/'light-card.f32','<f4').reshape(12,h,w) for k in ('today','mend','two')}
rows={k:[] for k in pick}
print('frame fields',list(HEAD['mend']['frames'][0])[:12])
with open(W['mend']/'planes.bin','rb') as f:
    for fr in HEAD['mend']['frames']:
        l,v=raw(fr,f); b=float((fr.get('beta') or [0.41])[0])
        for k in pick:
            i,j=P[k,0]//2,P[k,1]//2; s=np.s_[i-24:i+24,j-24:j+24]; a,va=l[s],v[s]
            lap=a-cv2.pyrUp(cv2.pyrDown(a),dstsize=(48,48)); en=cv2.sepFilter2D(lap*lap,-1,*[np.array([1,4,6,4,1],'f4')/16]*2)
            more=np.where(va>1.02*own(a),va-own(a),0)
            c=np.s_[22:27,22:27]; m=np.unravel_index(a[c].argmax(),(5,5)); m=(22+m[0],22+m[1])
            rows[k].append((fr['plane'],a[m],np.sqrt(en[m]),np.sqrt(b*va[m]),en[m]/max(b*va[m],1),max(en[m]-6*b*more[m],0)/max(b*own(a[m]),1),va[m]/own(a[m])))
won=0
for k in pick:
    t=np.array(rows[k]); s=t[:,1].argmax(); q=t[:,4].argmax(); z=t[:,5].argmax(); i,j=P[k,0]//2,P[k,1]//2; c=np.s_[1:3,i-2:i+3,j-2:j+3]
    say=lambda n:'plane %d light %.0f detail %.0f noise %.0f (%.0f times the long one\'s power) detail over noise, squared, %.0f'%(t[n,0],t[n,1],t[n,2],t[n,3],t[n,6],t[n,4])
    print('%d,%d brightest: %s\n     counts most today\'s way: %s\n     counts most when held against the long exposure\'s noise: plane %d (%.0f of it, the first %.0f)'%(*xy(k),say(s),say(q),t[z,0],t[z,5],t[q,5]))
    print('     green top of the folds: today %.0f round 1 %.0f round 2 %.0f'%tuple(v[c].mean(0).max() for v in F_.values())); won+=(t[q,1]<.5*t[s,1])&(t[q,6]<1.1)&(t[s,6]>5)
t=np.array(rows[pick[0]]); print('4263,5029, single planes 119 to 121 and 145 to 149:',[(int(a[0]),int(a[1]),int(a[4])) for a in t if a[0] in (119,120,121,145,146,147,148,149)])
print('at %d of %d the plane that counts most holds the long exposure, under half the sharp plane\'s light, and the sharp one is filled from the shorter exposure'%(won,len(pick)))
# all 311, the 64 and the rest
print('peak %.2f'%guard.peak)
