from gain import *
from scipy.stats import spearmanr
n='scar'; r=.42; a=.6; G=np.load('../m/scar-glints.npy'); x,y=G[:,0].astype(int),G[:,1].astype(int); L=np.load('../m/scar-lg.npy'); M=cv2.resize(np.load('../m/scar-master.npy').max(-1),(900,1002),interpolation=cv2.INTER_AREA); B=np.clip((cv2.GaussianBlur(M,(0,0),.8)*3-.12)/.4,0,1); d=((L[10]-L[2])*B)[y,x]
print('finished pair at 719 glints: right over left spread %.2f stops, 50 and 90 pct %s, over one stop %.0f %%, mean %.2f'%(d.std(),np.percentile(abs(d),[50,90]).round(2),100*(abs(d)>1).mean(),d.mean()))
V=np.load('../m/scar-first.npy'); zd=np.load('../m/scar-zd.npy'); z,c=np.load('../m/scar-z.npy'); k0=float(np.median(z[c>.5]))
q=[.5*np.log2((energy(V[2][...,i],zd,r,(a,0),k0)[y,x]+1)/(energy(V[0][...,i],zd,r,(-a,0),k0)[y,x]+1)) for i in range(3)]
print('colour: right over left, red less green: spread %.2f stops; red against green r %.2f'%((q[0]-q[1]).std(),np.corrcoef(q[0],q[1])[0,1]))
i=zd[y,x]; print('mean by thirds of the picture, left to right',[G[(x>=l)&(x<l+300),2].mean().round(2) for l in (0,300,600)],'by thirds of depth',[G[(i>=np.percentile(i,l))&(i<=np.percentile(i,l+33.4)),2].mean().round(2) for l in (0,33.3,66.6)])
