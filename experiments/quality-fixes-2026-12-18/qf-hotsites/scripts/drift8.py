import numpy as np,sys
sys.path.insert(0,r'C:/strehl-scratch/impl/wt/qf-hotsites/experiments/quality-fixes-2026-12-18/qf-hotsites/scripts')
sys.dont_write_bytecode=True
import paths
z=np.load(r'C:/strehl-scratch/impl/qf-hotsites/work/rule-p1-8.npz'); r=z['rows']; G=[int(v) for v in z['groups']]
g,x,y,lo,mean,md,hi,nb=r.T; key=y.astype(np.int64)*9504+x.astype(np.int64)
u,inv,c=np.unique(key,return_inverse=True,return_counts=True)
T=np.full((len(u),8),np.nan); NB=T.copy(); MD=T.copy()
gi=np.array([G.index(int(v)) for v in g]); T[inv,gi]=mean; NB[inv,gi]=nb; MD[inv,gi]=md
E=np.nanmedian(T,1); s=np.nonzero((c>=5)&(E>=20))[0]; s=s[np.argsort(-E[s])]
M=paths.placements(r'C:/strehl-scratch/impl/qf-hotsites/maps/p1-infocus.warpmap.txt')
P=sorted(M)
def travel(k,which):
    X,Y=paths.forward([k%9504],[k//9504],M,1.0); X,Y=X[:,0],Y[:,0]
    f=lambda q:np.hypot(np.ptp(X[q]),np.ptp(Y[q])); return f(which),f(slice(None))
np.set_printoptions(linewidth=200,precision=2,suppress=True)
Tn=T[s]/E[s][:,None]
quiet=(MD[s]<40)&(NB[s]<.15*T[s]+6)
fac=np.array([np.median(Tn[quiet[:,j],j]) for j in range(8)]); print('groups',G,'\nfactor per group (quiet strong sites)',fac,quiet.sum(0))
for n,k in enumerate(s):
    w=[P.index(G[j]) if G[j] in P else j for j in range(8) if not np.isnan(T[k,j])]
    t=travel(u[k],w); col='RGB'[int(u[k]%9504%2+u[k]//9504%2)]
    print(u[k]%9504,u[k]//9504,col,'E %.0f'%E[k],'travel seen/whole %.0f %.0f'%t,'share',np.round(np.nanmedian(NB[k]/T[k]),2),T[k].round(0),'around',np.nanmedian(MD[k]).round(0))
D=Tn/fac; q=quiet&~np.isnan(Tn)
print('spread of site/E on quiet: before factor %.3f, after %.3f (rms about 1)'%(np.sqrt(np.mean((Tn[q]-1)**2)),np.sqrt(np.mean((D[q]-1)**2))), 'group 0 only: before %.3f after %.3f'%(np.sqrt(np.mean((Tn[:,0][q[:,0]]-1)**2)),np.sqrt(np.mean((D[:,0][q[:,0]]-1)**2))))
for nme,cc in (('R',0),('G',1),('B',2)):
    m=np.array([int(u[k]%9504%2+u[k]//9504%2)==cc for k in s]); print(nme,'first group factor',np.round(Tn[m,0][quiet[m,0]],2))
one=(c==1); e1=E[one]; share=(np.nanmax(NB[one],1)/e1)
for t in (20,40,80,160): 
    m=e1>=t; print('real light seen in one group, >=%d DN:'%t,m.sum(),'share quantiles 0/1/5/50 %%:',np.quantile(share[m],[0,.01,.05,.5]).round(2))
    m2=(c>=5)&(E>=t); print('   recurring:',m2.sum(),'share quantiles 50/90/100:',np.quantile(np.nanmedian(NB[m2]/T[m2],1),[.5,.9,1]).round(2))
