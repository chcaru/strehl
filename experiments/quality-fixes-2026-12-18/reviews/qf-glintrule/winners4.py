"""E and F. Which plane wins, by my own build of the merged branch (312cc1f03), in four tests.
 1. Filled sites (the author's kinds, noise.npz): does the rule choose the planes that borrow their shorter exposure (odd in the list, about five times the noise told) more often than their share, and more than today? A merge that takes noise for detail runs to the noisier planes.
 2. The same sites: how far the winner lies from the plane with most fine structure (thin.py's), today and with the rule. Taking noise for detail scatters the winners.
 3. Neighbours: the share of filled sites whose winner is over 3 planes from the middle of its 5 x 5.
 4. The named places: winners by size.
    python -B winners4.py <subject> [x,y ...]"""
import subprocess, shutil, psutil, time, threading
from lib4 import *
from mine import guard
guard(6); n,*at=sys.argv[1:]; at=[tuple(map(int,p.split(','))) for p in at]; P='G:/strehl-work/qf-review-joinblack/bin/strehl-head.exe'; h=head(n); W_,H_=h['rect'][2:]; x0,y0,w,hh=frame(n); F=[f['plane'] for f in h['frames']]; idx=np.full(max(F)+1,-1); idx[F]=np.arange(len(F)); won={}
for a,sw in (('today',{}),('rule',{'STREHL_PYRAMID_ONE_EXPOSURE':'on'})):
    out=R4/('win-'+n); shutil.rmtree(out,ignore_errors=True)
    with Hold('gpu','winners of '+n):
        if memory()[0]<12: sys.exit('memory %.1f GB: not begun'%memory()[0])
        p=subprocess.Popen([P,'window',str(B/'store3'/n),'--on','processor','--winner','--out',str(out),'--filled-by',h['build'],'--camera','ILCE-7CR:100']+[z for k,v in sw.items() for z in ('--set',k+'='+v)],env=env(STREHL_CACHE_DIR=str(R4/'cache')),stdout=subprocess.DEVNULL,stderr=open(R4/'win.err','w')); q=psutil.Process(p.pid); top=0
        while p.poll() is None:
            try: m=q.memory_info(); top=max(top,getattr(m,'peak_wset',m.rss))
            except psutil.Error: pass
            time.sleep(.2)
    assert p.returncode==0,(R4/'win.err').read_text()[-800:]
    print(n,a,'engine peak %.2f GB'%(top/2**30),flush=True); won[a]=[]; ww,h2,k=W_,H_,0
    while (out/('winner-%d.i32'%k)).exists(): won[a].append(np.fromfile(out/('winner-%d.i32'%k),'<i4').reshape(h2,ww)); ww,h2,k=(ww+1)//2,(h2+1)//2,k+1
    shutil.rmtree(out)
f=GR/n/'noise.npz'
if f.exists():
    z=np.load(f); T=np.load(R4/('thin-%s.npz'%n)); s,q=T['S'],T['Q']; Q=np.where(s[0]>s[1],q[0],q[1]); Q=np.rot90(Q,-1)[0::2,0::2]; e=np.zeros((H_,W_),bool); e[60:-60,60:-60]=True
    for kind in ('core','fill','edge','plain'):
        m=z[kind]&e
        for a in won:
            v=won[a][0]; i=idx[np.clip(v,0,len(idx)-1)]; ok=m&(v>=0)&(i>=0); mid=nd.median_filter(v,5); print('%-6s %-6s %6d sites: winner borrows %.2f; from the plane of most fine structure: middle %.0f planes, over 5 at %.2f; over 3 planes from its neighbours %.3f'%(kind,a,ok.sum(),(i[ok]%2).mean(),np.median(np.abs(v-Q)[ok]),(np.abs(v-Q)[ok]>5).mean(),(np.abs(v-mid)[ok]>3).mean()),flush=True)
for x,y in at:
    X,Y=x-x0,y-y0; i,j=X//2,(2*W_-1-Y)//2                                         # upright to lying: rot90 by one turn: upright[r,c]=lying[c,w-1-r]
    print('%d,%d'%(x,y))
    for a in won:
        for k in range(5):
            r=max(4>>k,1); v=won[a][k][max((i>>k)-r,0):(i>>k)+r+1,max((j>>k)-r,0):(j>>k)+r+1]; p,c=np.unique(v,return_counts=True); print('   %-6s size %d: '%(a,k)+' '.join('%d x%d'%t for t in sorted(zip(p.tolist(),c.tolist()),key=lambda t:-t[1])[:7]))
        if n=='scarab' and a=='rule': print(won[a][0][i-3:i+4,j-3:j+4])
