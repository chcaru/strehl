"""python each.py NAME COL S : every real glint asked by itself. The iris and the focus step are held at the shared fit's; the lens's ten errors are free for each glint.
If the lean belonged to the mirrors, each glint would have its own; if to the lens, all agree. Also: does a glint's lean go with how unevenly it lights the iris?"""
import sys; from chain import *; import contextlib, io
n,c,S=sys.argv[1],sys.argv[2],int(sys.argv[3]); D='G:/strehl-work/tb4-wild-stars/m/'; L=torch.load(D+f'gpu-{n}-{c}.pt',weights_only=False); q,per,chi=L['R']['all']; d=np.load(D+f'{n}-stars.npz'); N=int(d['N']); js=np.arange(-N,N+1); js=js[1::2] if N%2 else js[::2]; P=d['P'][:S,'gbr'.index(c)][:,js+N]; wl={'g':1.,'r':600/535,'b':465/535}[c]; out=[]
for i in range(S):
    st={k:q[k][i:i+1].clone() for k in ('xy','f','as','am','size')}; st.update(W=q['W'].clone(),fc=q['fc'].clone(),c=q['c'].clone()); a,p,x=fit(P[i:i+1],js,L['fc0'],L['c0'],iters=60,hold=('pup','cf','fc','c'),star0=st,lensmask=LM,verbose=0,wl=wl)[:3]
    out.append([*a['W'].tolist(),strehl(a['W']),float(p[0]),float(x[0]),*a['am'][0].tolist(),*a['as'][0].tolist(),float(a['size'][0])])
o=np.array(out); np.save(f'G:/strehl-work/tb4-review-stars/m/each-{n}-{c}.npy',o); m=lambda v:'%+.3f (middle half %+.3f to %+.3f)'%(np.median(v),*np.percentile(v,[25,75]))
print(n,c,'coma y',m(o[:,2]),'| coma x',m(o[:,3]),'| tref y',m(o[:,4]),'x',m(o[:,5]),'| sph',m(o[:,6]),'| S',m(o[:,12])); print('  glints whose coma y has the shared sign',int((np.sign(o[:,2])==np.sign(np.median(o[:,2]))).sum()),'of',S,'| corr of coma y with the glint\'s own slope of light on rows',np.corrcoef(o[:,2],o[:,15])[0,1].round(2),'| best explained half: coma y',np.median(o[o[:,14]>np.median(o[:,14]),2]).round(3))
