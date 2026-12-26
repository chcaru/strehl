"""B. The scatter of flat blown light between folds of disjoint planes, the rule off and on, planes with their own shorter exposure against planes with a borrowed one. (fold 0 - fold 2) over the root of two is one fold's error among own planes, (fold 1 - fold 3) among borrowed ones, as a share of ONE filled plane's noise by the injected model at that light. Flat: over 16,000 DN in the least of 7 x 7 px in all four folds without the rule, and the mean of the four without structure there (the greatest of 7 x 7 within 8 % of the least). Second measure on all blown px. The difference is high-passed too (less its own 5 px mean), so a step of level between folds is told apart from grain.
    python -B subnoise.py"""
from lib3 import *
for n in ('scarab','dragonfly'):
    h=head(n); D=R/'subset'/n; F={}
    for r in range(4):
        for u in ('off','on'):
            a=json.load(open(D/('fold-%d-%s'%(r,u))/'fold.json')); w_,h_=a['size']; v=np.fromfile(D/('fold-%d-%s'%(r,u))/'light-card.f32','<f4').reshape(-1,h_,w_); g=np.empty((2*h_,2*w_),'<f4'); k=0
            for p,(dx,dy,c) in zip(v,a['sites']):
                if c==1: g[dy::2,dx::2]=p; k+=1
            assert k==4; F[r,u]=g
    lo=np.min([nd.minimum_filter(F[r,'off'],7) for r in range(4)],0); m=np.mean([F[r,'off'] for r in range(4)],0); hi=nd.maximum_filter(m,7); ml=nd.minimum_filter(m,7)
    one=np.sqrt(80**2*(1.78+.404*np.maximum(m,0)/80)); blown=lo>16000
    print(n,'blown px',int(blown.sum()))
    for word,q in (('flat to 8 %',blown&(hi<1.08*ml)),('flat to 15 %',blown&(hi<1.15*ml)),('all blown',blown),('dark ground, 100 to 400 DN',(ml>100)&(hi<400))):
        q=q.copy(); q[:200]=q[-200:]=False; q[:,:200]=q[:,-200:]=False
        if q.sum()<50: print('  ',word,int(q.sum()),'too few'); continue
        o=one if 'dark' not in word else np.sqrt(1.78+.404*np.maximum(m,0))
        for u in ('off','on'):
            s=''
            for w,(a,b) in (('own',(0,2)),('borrowed',(1,3))):
                d=(F[a,u]-F[b,u])/2**.5; g=d-nd.uniform_filter(d,5)
                s+=' | %s: rms %.3f, middle %.3f, grain alone rms %.3f, middle %.3f'%(w,np.sqrt(((d/o)[q]**2).mean()),np.median(np.abs((d/o)[q]))/.6745,np.sqrt(((g/o)[q]**2).mean()),np.median(np.abs((g/o)[q]))/.6745)
            print('   %-28s %6d px, rule %-3s%s'%(word,q.sum(),u,s),flush=True)
