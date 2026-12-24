"""the exponent that makes a glint's light in the finished pair equal to the light planted: matte scarab with planted light, same steps."""
from gain import *; import json
a=.6; us=[(-a,0),(0,0),(a,0)]; P=json.load(open('../m/plac.json')); x,y,ax=(np.array(P[k]) for k in ('x','y','ax')); o=(x>40)&(x<440)&(y>40)&(y<440); x,y,ax=x[o],y[o],ax[o]; t=np.log2((1+a*ax)/(1-a*ax)); Q=np.load('../m/plac-linear.npy'); zd=cv2.medianBlur(np.load('../m/scar-zd.npy')[P['y0']:P['y0']+480,P['x0']:P['x0']+480],5)
V=np.load('../m/scar-views.npy'); zr=np.load('../m/scar-zd2.npy'); z,c=np.load('../m/scar-z.npy'); k0=float(np.median(z[c>.5])); G=np.load('../m/scar-glints.npy'); gx,gy=G[:,0].astype(int),G[:,1].astype(int)
er=np.stack([energy(V[i],zr,.42,(u,0.),k0) for i,u in ((2,-a),(6,0),(10,a))]); 
for sig in (1.2,1.6,2.2):
    for pc in (30,45,60):
        er=np.stack([energy(V[i],zr,.42,(u,0.),k0,sig=sig) for i,u in ((2,-a),(6,0),(10,a))]); eps=np.percentile(er[1],pc); out=[]
        for q in (0,1):
            e=[energy(v,zd,.42,u,130.,sig=sig) for v,u in zip(Q[q],us)]; l=[cv2.GaussianBlur(.5*np.log2((k+eps)/(e[1]+eps)),(0,0),.7) for k in (e[0],e[2])]; out.append((l[1]-l[0])[y,x])
        l=[cv2.GaussianBlur(.5*np.log2((k+eps)/(er[1]+eps)),(0,0),.7) for k in (er[0],er[2])]; print('sigma',sig,'floor pct',pc,'planted: r %.3f slope %.2f; matte null spread %.3f; real spread %.2f'%(np.corrcoef(t,out[1])[0,1],np.polyfit(t,out[1],1)[0],out[0].std(),(l[1]-l[0])[gy,gx].std()))
