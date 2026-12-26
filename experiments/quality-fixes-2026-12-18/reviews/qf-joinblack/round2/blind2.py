"""Blind, round 2: today, round 1 and round 2 at the 28 places of round 1 and at 12 fresh ones, in an order kept in a key that the judge is not told of.
The rule for the fresh ones, fixed before any of them was seen (seed 2612): not within 96 px of the 28 nor of the author's twelve, 210 px from the edges, 96 px from each other;
 4 of my 311 glints at random; 4 at random from the tenth of the 32 px cells where today's fold and round 2's differ most (by the log, which does not say which is better);
 2 at random from the dark cells (middle under 300 DN) within 48 px of a glint; 2 at random from the lit cells over 48 px from any glint.
Each place: R, one plane at its sharpest as TODAY joins it (so not kind to the mends), then A, B, C; upper row bright, lower row the light over five. 80 px at 3 x.
    python -B blind2.py make | tell <answers.json>"""
import sys, json, cv2
from mine import *
from win import *
from blind import show, M
OUT_=pathlib.Path('G:/strehl-work/qf-review-joinblack/r2'); EYE=OUT_/'sheets'; KEY=OUT_/'kept-apart/key.json'
AUTHOR=[(3835,5157),(3860,5318),(4100,4904),(4100,4912),(4140,4500),(4263,5029),(4290,4640),(4484,5320),(4500,4720),(4595,4212),(4628,5200),(5100,5480)]
ARMS=('today','mend','two')
def make():
    guard(); r=np.random.default_rng(2612); A={k:fold(k) for k in ARMS}; g=A['today'][...,1]; H,V=g.shape
    old=json.load(open('C:/strehl-scratch/impl/wt/qf-review-joinblack/experiments/quality-fixes-2026-12-18/reviews/qf-joinblack/blind-key.json'))
    at=lambda x,y:(x-3584,2*w-1-(y-3916))
    places=[(o[0],*at(o[1],o[2])) for o in old]; shut=[at(*p) for p in AUTHOR]+[p[1:] for p in places]
    P=np.load('G:/strehl-work/qf-review-joinblack/glints-today.npy')
    def draw(cands,n,word):
        got=0
        for k in r.permutation(len(cands)):
            a,b=map(int,cands[k])
            if not(210<=a<H-210 and 210<=b<V-210) or min(np.hypot(a-c,b-d) for c,d in shut)<96: continue
            places.append((word,a,b)); shut.append((a,b)); got+=1
            if got==n: return
        print('only',got,word)
    C=32; hh,vv=H//C,V//C; cell=lambda a:a[:hh*C,:vv*C].reshape(hh,C,vv,C).swapaxes(1,2).reshape(hh,vv,-1)
    d=cell(abs(np.log(np.maximum(A['two'],0)+60)-np.log(np.maximum(A['today'],0)+60)).max(2)).mean(-1); mid=np.median(cell(g),-1)
    from scipy import ndimage as nd
    n_=np.ones((H,V),bool); n_[P[:,0],P[:,1]]=False; dist=nd.distance_transform_edt(n_)[C//2::C,C//2::C][:hh,:vv]
    mids=lambda m:np.argwhere(m)*C+C//2
    inner=np.zeros((hh,vv),bool); inner[7:-7,7:-7]=True
    draw(P[:,:2],4,'new glint'); draw(mids(inner&(d>=np.quantile(d[inner],.9))),4,'new changed'); draw(mids(inner&(mid<300)&(dist<48)),2,'new dark'); draw(mids(inner&(mid>=300)&(dist>48)),2,'new lit')
    want=np.zeros(len(places)); own=[None]*len(places)
    for n,p in planes('today'):
        for k,(w_,a,b) in enumerate(places):
            c=p[a-40:a+40,b-40:b+40]; f=np.log(np.maximum(cv2.GaussianBlur(c[...,1],(0,0),.8),0)+30); s=((f-cv2.GaussianBlur(f,(0,0),3))[20:60,20:60]**2).mean() if 'glint' not in w_ else cv2.blur(c[...,1],(3,3))[36:45,36:45].max()
            if s>want[k]: want[k]=s; own[k]=c.copy()
    EYE.mkdir(exist_ok=True); KEY.parent.mkdir(exist_ok=True); order=r.permutation(len(places)); key=[]; ims=[]
    for n,k in enumerate(order):
        w_,a,b=places[k]; cut={m:v[a-40:a+40,b-40:b+40] for m,v in A.items()}; gain=.8/max(np.percentile(np.maximum(cut['today']@M,0),92),.004)
        o=[ARMS[i] for i in r.permutation(3)]; key.append([w_,*map(int,upright(a,b)),*o])
        rows=[np.hstack([x for v in [own[k]]+[cut[m] for m in o] for x in (np.rot90(show(v,q)).repeat(3,0).repeat(3,1),np.full((240,6,3),90,'u1'))]) for q in (gain,gain/5)]
        im=np.vstack([np.full((22,rows[0].shape[1],3),0,'u1'),rows[0],np.full((6,rows[0].shape[1],3),90,'u1'),rows[1]]).copy()
        for t,x in (('place %d   R'%(n+1),4),('A',246+110),('B',492+110),('C',738+110)): cv2.putText(im,t,(x,16),0,.5,(255,255,0),1)
        ims.append(im)
    for s in range(0,len(ims),2): cv2.imwrite(str(EYE/('sheet-%02d.png'%(s//2+1))),np.vstack([ims[s],np.full((14,ims[s].shape[1],3),30,'u1'),*ims[s+1:s+2]])[...,::-1])
    json.dump(key,open(KEY,'w')); print(len(ims),'places,',len(places)-28,'fresh; peak %.2f'%guard.peak)
def tell(f):
    key,said=json.load(open(KEY)),json.load(open(f)); T={}
    for n,(w_,x,y,*o) in enumerate(key):
        a=said[str(n+1)]; b,z=[None if c is None else o['ABC'.index(c)] for c in (a['best'],a['worst'])]
        t=T.setdefault('fresh' if w_.startswith('new') else 'the 28',{}); word='alike' if b is None else 'best '+b; t[word]=t.get(word,0)+1
        if z: t['worst '+z]=t.get('worst '+z,0)+1
        print(n+1,w_,x,y,'best',b,'worst',z,'|',a.get('why','')[:150])
    print(T)
if __name__=='__main__': make() if sys.argv[1]=='make' else tell(sys.argv[2])
