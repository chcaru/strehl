"""Question 8, blind. Places by a rule, not by eye: `python -B blind.py make` picks them (seed 41), lays the two folds side by side in an order kept in a key that is not read before the answers, and draws them at 3 x with one display for both.
   glints: 12 of my 311, drawn at random; hairs: the 6 strongest thin lines (Frangi-like, 2 px) within 14 px of a glint, one a cell of 128 px; pits: the 6 deepest basins of 12 px over 24 px from any glint... flat: the 4 calmest cells.
   Columns: sharp plane (as today joins it), then A and B."""
import sys, cv2
from mine import *
from win import *
from scipy import ndimage as nd
R=pathlib.Path('G:/strehl-work/qf-review-joinblack')
M=np.array([[18.3,-2.05,-.32],[-2.16,11.12,-2.68],[-3.46,-8.2,24.77]])*1e-5
def show(v,gain):
    v=np.maximum(v@M,0)*gain; v=v/(1+v*.35)*1.35; return (255*np.clip(v,0,1)**(1/2.2)).astype('u1')
def make():
    guard(); r=np.random.default_rng(41); A={k:fold(k) for k in ('today','mend')}; g=A['today'][...,1]; H,V=g.shape; e=210
    P=np.load(R/'glints-today.npy'); picks=[('glint',int(a),int(b)) for a,b,_ in P[np.sort(r.choice(len(P),12,replace=False))]]
    near=np.ones((H,V),bool); near[P[:,0],P[:,1]]=False; d=nd.distance_transform_edt(near)
    l=np.log(np.maximum(cv2.GaussianBlur(g,(0,0),1.5),0)+30); xx=cv2.Sobel(l,cv2.CV_32F,2,0,ksize=5); yy=cv2.Sobel(l,cv2.CV_32F,0,2,ksize=5); xy=cv2.Sobel(l,cv2.CV_32F,1,1,ksize=5)
    q=np.sqrt((xx-yy)**2/4+xy**2); big,small=(xx+yy)/2+q,(xx+yy)/2-q; line=np.where(np.abs(small)<.3*big,big,0)
    def best(score,n,cell=128):
        out=[]; s=score.copy(); s[:e]=s[-e:]=-1e9; s[:,:e]=s[:,-e:]=-1e9
        for _ in range(n):
            a,b=np.unravel_index(s.argmax(),s.shape); out.append((int(a),int(b))); s[max(a-cell,0):a+cell,max(b-cell,0):b+cell]=-1e9
        return out
    line=cv2.blur(line,(9,9)); picks+=[('hair',a,b) for a,b in best(np.where((d>4)&(d<14),line,-1e9),6)]
    c=np.log(cv2.GaussianBlur(g,(0,0),12)+20)-np.log(cv2.GaussianBlur(g,(0,0),4)+20); picks+=[('pit',a,b) for a,b in best(np.where(d>24,c,-1e9),6)]
    s=nd.generic_gradient_magnitude(l,nd.sobel); picks+=[('flat',a,b) for a,b in best(np.where((d>40)&(cv2.blur(g,(33,33))>80),-cv2.blur(s,(33,33)),-1e9),4)]
    # sharp plane at each place: greatest fine detail in 32 px
    want=np.zeros(len(picks)); own=[None]*len(picks)
    for n_,p in planes('today'):
        for k,(w_,a,b) in enumerate(picks):
            c=p[a-40:a+40,b-40:b+40]; f=np.log(np.maximum(cv2.GaussianBlur(c[...,1],(0,0),.8),0)+30); s=((f-cv2.GaussianBlur(f,(0,0),3))[20:60,20:60]**2).mean() if w_!='glint' else cv2.blur(c[...,1],(3,3))[36:45,36:45].max()
            if s>want[k]: want[k]=s; own[k]=c.copy(); 
    key=[]; rows=[]
    for k,(w_,a,b) in enumerate(picks):
        cut={n:v[a-40:a+40,b-40:b+40] for n,v in A.items()}; gain=.8/max(np.percentile(np.maximum(cut['today']@M,0),93 if w_!='glint' else 90),.004)
        order=['today','mend'] if r.random()<.5 else ['mend','today']; key.append([w_,*map(int,upright(a,b)),*order])
        ims=[np.rot90(show(v,gain)).repeat(4,0).repeat(4,1) for v in (own[k],cut[order[0]],cut[order[1]])]
        im=np.hstack([x for v in ims for x in (v,np.full((320,8,3),90,'u1'))][:-1]).copy(); cv2.putText(im,'%d %s'%(k+1,w_),(6,18),0,.55,(255,255,0),1); rows.append(im)
    (R/'eye').mkdir(exist_ok=True); json.dump(key,open(R/'eye/key.json','w'))
    for s in range(0,len(rows),4): 
        two=[np.vstack([x for v in rows[s+i:s+i+2] for x in (v,np.full((8,v.shape[1],3),90,'u1'))]) for i in (0,2)]
        cv2.imwrite(str(R/('eye/blind-%d.png'%(s//4))),np.hstack([two[0],np.full((two[0].shape[0],16,3),30,'u1'),two[1]])[...,::-1])
    print(len(rows),'places; peak %.2f'%guard.peak)
if __name__ == "__main__": make()
