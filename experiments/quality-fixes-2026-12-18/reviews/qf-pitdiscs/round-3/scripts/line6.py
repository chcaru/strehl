"""Line 6, written anew: grain that the form lets into the DARKEST TENTH of the places it repairs. Noise drawn by the window's own variance, weights held (noise6.py), before the clamp; only grain of about 2 to 8 px (the band of the
texture measure), since that is what an eye sees in a dark part and what a loud form raises. Where: the form acts (its own mask over 1/2), away from the cut edges, and today's green under a blur of 6 px is among the darkest tenth there.
WIN python line6.py <arm> ...    each arm: grain over today's, at the median and at 1 px in 20."""
import sys, numpy as np, cv2, replay as r, blocks as b
MED,HIGH=1.10,1.50; G=b.Gs; A=np.load(r.G/'out/my-rule.npy')[...,1]; lo=r.upright(r.window(),np.load(r.G/'out/lo.npy'))[...,1]; soft=G(np.ascontiguousarray(A),6); e=684 if r.W=='dragonfly' else 300; inn=np.zeros(A.shape,bool); inn[e:-e,e:-e]=True
up=lambda m: np.rot90(m,1).repeat(2,0).repeat(2,1); grain=lambda n: np.sqrt(sum(G(b.fine(np.ascontiguousarray(x))**2,4) for x in np.load(r.G/f'n6-{n}.npy'))/2); T0=grain('today'); O=grain('one')
MASK={'Q1':'m-Q1','loud':'m-Q1','Q3':'m-Q3'}
def place(n):
    m=(np.load(r.G/'out/v-c2-mask.npy') if n=='c2' else up(np.load(r.G/f'out/{MASK[n]}.npy')))>.5; m&=inn; q=np.quantile(soft[m],.1); return m&(soft<=q),q,m
if __name__=='__main__':
    for n in sys.argv[1:]:
        k,q,m=place(n); N=grain(n); x=N[k]/np.maximum(T0[k],.02); md,hi=np.quantile(x,(.5,.95)); f='out/v-c2.npy' if n=='c2' else f'out/v-{n}.npy'; free='' if n=='loud' else ' | the clamp writes %.0f %%'%(100*(np.abs(np.load(r.G/f)[...,1]-lo)<1e-3)[k].mean())
        print('%-9s %-5s acts on %d px, darkest tenth %d px under %.0f DN: grain over today median %.3f, 1 in 20 %.2f  %s | DN: today %.2f, arm %.2f, one sharp plane %.2f | all it repairs: %.3f, %.2f%s'%(r.W,n,m.sum(),k.sum(),q,md,hi,'PASS' if md<=MED and hi<=HIGH else 'FAIL',np.median(T0[k]),np.median(N[k]),np.median(O[k]),*np.quantile(N[m]/np.maximum(T0[m],.02),(.5,.95)),free))
