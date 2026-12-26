"""Made stacks of round 2, rendered by the engine whole, under the card's lock.
    python -B made2.py bytes <program> <main's program>      the coloured glints of round 1: unset against main's, card and processor, picture, master and depth; every combination of the two switches, card against processor
    python -B made2.py ground <program>                       a blown ground over most of the frame: does the rule still act, and does the card write what the processor writes
    python -B made2.py flat <program>                         flat clipped light, flat light on the ramp, a dark ground beside them; new noise for each of 6 seeds: temporal noise against the injected model"""
import sys, shutil, hashlib
import madestack as M
from hold import *
import numpy as np, tifffile
R=MINE/'r2/made'
glints_light=M.light
def flat(x,y,c,plane):
    ink=(.8,1,.7)[c]; g=np.full(x.shape,100.*ink)
    box=lambda x0,x1,y0,y1:(x>=x0)&(x<x1)&(y>=y0)&(y<y1)
    g=np.where(box(40,240,40,240),60000.*ink,g); g=np.where(box(300,500,40,240),13000.*ink,g)
    for k in range(24):                                                          # a comb of small clipped squares on the dark ground: the ground between them is filled from the shorter exposure
        i,j=k%8,k//8; g=np.where(box(60+60*i,66+60*i,300+60*j,306+60*j),60000.*ink,g)
    return g
def ground(x,y,c,plane):
    g=glints_light(x,y,c,plane); return np.where(np.hypot((x-320)/250,(y-256)/200)>1,60000.,g)
KIND={'glints':glints_light,'flat':flat,'ground':ground}
def make(kind,seed,planes):
    d=R/('%s-%d'%(kind,seed))
    if d.exists(): shutil.rmtree(d)
    M.light=KIND[kind]; M.SEED=seed; M.make(d,planes) if kind!='glints' else M.make(d,planes); return d
def ready(program,d):
    m=d/'map.txt'; m.write_text(m.read_text().replace('DIGEST','0'*16),newline='\n')
    import re
    code,said=M.call(program,['shots',str(d/'made'),'--at','0,0,64,64,1','--map',str(m),'--planes','0','--out',str(d/'x')],d)
    digest=[x for x in re.findall(r'\b[0-9a-f]{16}\b',said) if x!='0'*16]; m.write_text(m.read_text().replace('0'*16+'\nframes',digest[0]+'\nframes'),newline='\n')
def render(program,d,fold,**sw):
    for again in range(4):
        out=[d/'photo.tiff',d/'master.tiff']; [p.unlink() for p in d.glob('photo*')]; out[1].unlink(missing_ok=True)
        code,said=M.call(program,['stack',str(d/'made'),'--merge','pyramid','--srgb','--out',str(out[0]),'--linear-master',str(out[1])],d,STREHL_GPU_FOLD=fold,STREHL_DEPTH_MAP='on',STREHL_DECODE_THREADS='4',STREHL_READ_AHEAD_MB='2048',STREHL_PYRAMID_WORKERS='2',**sw)
        if code and 'was not re-mapped' in said: print('  (stopped by the upload buffer; once more)',flush=True); continue
        if code: raise SystemExit(said[-1800:])
        break
    on='gpu fold        : ON' in said; assert on==(fold!='off'),said[-1500:]
    pic=hashlib.sha256(tifffile.imread(out[0]).tobytes()).hexdigest()[:12]; mas=hashlib.sha256(out[1].read_bytes()).hexdigest()[:12]; dep=[hashlib.sha256(p.read_bytes()).hexdigest()[:12] for p in d.glob('photo.depth.tif')]
    return (pic,mas,*dep),tifffile.imread(out[1]).astype(float)
SW={'unset':{},'colour':{'STREHL_HIGHLIGHT_EDGE':'colour'},'long':{'STREHL_HIGHLIGHT_EDGE':'long'},'rule':{'STREHL_PYRAMID_ONE_EXPOSURE':'on'},'long+rule':{'STREHL_HIGHLIGHT_EDGE':'long','STREHL_PYRAMID_ONE_EXPOSURE':'on'},'colour+rule':{'STREHL_HIGHLIGHT_EDGE':'colour','STREHL_PYRAMID_ONE_EXPOSURE':'on'}}
if __name__=='__main__':
    what,prog,*more=sys.argv[1:]
    d={} 
    if what=='bytes':
        s=make('glints',20261225,12)
        with Hold('gpu','made stack bytes'):
            ready(prog,s); g={}
            for f in ('off','on'):
                g[f,'main']=render(more[0],s,f)
                for k in SW: g[f,k]=render(prog,s,f,**SW[k])
                for k in ('main',*SW): print('processor' if f=='off' else 'card',k,g[f,k][0],flush=True)
        for f in ('off','on'): print(f,'unset against main\'s: picture, master, depth',[a==b for a,b in zip(g[f,'main'][0],g[f,'unset'][0])])
        for k in SW: print('%-12s card against processor: %s, %d values apart; against unset %d of %d'%(k,'ALL FILES EQUAL' if g['off',k][0]==g['on',k][0] else 'DIFFERENT',(g['off',k][1]!=g['on',k][1]).sum(),(g['on',k][1]!=g['on','unset'][1]).sum(),g['on',k][1].size))
    if what=='ground':
        for kind in ('ground',):
            s=make(kind,31,12)
            with Hold('gpu','made stack ground'):
                ready(prog,s); g={(f,k):render(prog,s,f,**SW[k]) for f in ('off','on') for k in ('unset','rule','colour+rule')}
            print(kind,'share of the frame that is clipped %.2f'%(g['on','unset'][1][...,1]>.8*g['on','unset'][1].max()).mean())
            for k in ('unset','rule','colour+rule'):
                a,b=g['off',k][1],g['on',k][1]; print('%-12s card against processor: %d of %d values apart, most %.3g of a top of %.3g; the rule changes %d values on the processor, %d on the card'%(k,(a!=b).sum(),a.size,abs(a-b).max(),a.max(),(a!=g['off','unset'][1]).sum(),(b!=g['on','unset'][1]).sum()))
            np.savez(R/'ground.npz',**{'%s_%s'%k:v[1].astype('f4') for k,v in g.items()})
    if what=='flat':
        N=16; res={}
        made=[make('flat',seed,N) for seed in range(101,107)]
        with Hold('gpu','made stacks flat, six seeds'):
            for s in made:
                ready(prog,s)
                for k in ('unset','rule','colour','colour+rule'): res.setdefault(k,[]).append(render(prog,s,'on',**SW[k])[1].astype('f4'))
                print(s.name,'done',flush=True)
        [shutil.rmtree(s) for s in made]
        np.savez(R/'flat.npz',**{k:np.stack(v) for k,v in res.items()})
    if what=='untouched':
        """Claim 8 on another stack: the made coloured glints, three planes joined off and with `colour`; a site is untouched where the brightest code of its 8 x 8 photosites is under the ramp."""
        from mine import Place,ramp
        s=make('glints',7,12); tot=np.zeros(4,int)
        with Hold('gpu','made stack single planes'):
            ready(prog,s)
            for e in ('off','colour'):
                code,said=M.call(prog,['shots',str(s/'made'),'--at','40,40,400,300,1','--map',str(s/'map.txt'),'--planes','2,5,8','--joined','--out',str(s/e)],s,STREHL_HIGHLIGHT_EDGE=e,STREHL_DECODE_THREADS='2'); 
                if code: raise SystemExit(said[-1500:])
        for q in (2,5,8):
            P=Place(str(s/'off'),q); g=np.fromfile(s/'colour'/('joined-%d.f32'%q),'<f4').reshape(P.shape); b=np.fromfile(s/'colour'/('base-%d.f32'%q),'<f4').reshape(P.shape); at=ramp(P.window)==0
            row=np.array([(g!=b)[at].sum(),at.sum(),(g!=b)[~at].sum(),(~at).sum()]); tot+=row; print('plane',q,'untouched sites changed %d of %d; must not be none: touched ones %d of %d; today changes %d of the untouched'%(*row,(P.engine!=P.engine_long)[at].sum()))
        print('together %d of %d; %d of %d'%tuple(tot))
