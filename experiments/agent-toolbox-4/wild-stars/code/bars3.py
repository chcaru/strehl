"""python bars3.py : the standard error of every pixel of the merge, and its test on two halves of the planes"""
import numpy as np, glob, json, re, cv2
D='../m/beetle-reps/'; ids=sorted(int(re.findall(r'all-(\d+)',f)[0]) for f in glob.glob(D+'all-*.npy')); ids=[i for i in ids if i and all(__import__('os').path.exists(D+f'{t}-{i}.npy') for t in('even','odd'))]; print('draws',ids)
base={t:np.load(D+f'{t}-0.npy') for t in ('all','even','odd')}; rep={t:np.stack([np.load(D+f'{t}-{i}.npy',mmap_mode='r')[[1,2,4,11,0,3]] for i in ids]) for t in base}         # four green sites, one red, one blue
B={t:base[t][[1,2,4,11,0,3]] for t in base}; var={}; bias={}
for t in base: m=rep[t].mean(0); var[t]=((rep[t]-m)**2).sum(0)/(len(ids)-1); bias[t]=m-B[t]
sm=lambda v,s=1.5:np.stack([cv2.GaussianBlur(x.astype(np.float32),(0,0),s) for x in v]); V={t:sm(var[t]) for t in var}; b=12; cut=(slice(None),slice(40,-40),slice(40,-40))
d=(B['even']-B['odd'])[cut]; pred=np.sqrt(V['even']+V['odd'])[cut]; rob=lambda x:np.median(abs(x-np.median(x)))/.6745
print('standard error, whole merge, DN: 10,50,90,99 pct',np.percentile(np.sqrt(V['all'][:4]),[10,50,90,99]).round(2),' level median',np.median(B['all'][:4]).round(1))
wh=B['all'][:4].mean(0); loc=cv2.GaussianBlur(wh,(0,0),4); act=np.sqrt(cv2.GaussianBlur((wh-cv2.GaussianBlur(wh,(0,0),2))**2,(0,0),4))/np.sqrt(V['all'][:4].mean(0)); a=np.broadcast_to(act[None],B['all'].shape)[cut]
rows=[]
for nm,ch in (('green',slice(0,4)),('red',slice(4,5)),('blue',slice(5,6))):
    z=(d/pred)[ch]; aa=a[ch]; q=np.percentile(aa,[0,10,25,50,75,90,100]); r=[(round(float(lo),1),round(float(hi),1),round(float(rob(z[(aa>=lo)&(aa<hi)])),2),round(float((abs(z[(aa>=lo)&(aa<hi)])<1).mean()),2),round(float((abs(z[(aa>=lo)&(aa<hi)])<2).mean()),2)) for lo,hi in zip(q[:-1],q[1:])]; rows.append((nm,r)); print(nm,'texture over grain from,to | spread of (half A less half B)/claimed | within 1, 2 claimed errors'); [print('   ',x) for x in r]
# does a bigger claimed error mean a bigger found one? flat places only
fl=(a<np.percentile(a,25))[:4]; p=pred[:4][fl]; e=d[:4][fl]; q=np.percentile(p,np.linspace(0,100,9)); cal=[(float(np.sqrt((p[(p>=l)&(p<h)]**2).mean())),float(rob(e[(p>=l)&(p<h)]))) for l,h in zip(q[:-1],q[1:])]; print('claimed, found DN',np.round(cal,2).tolist())
print('null: halves of the same planes? shuffled claim',round(float(rob((e/np.random.default_rng(1).permutation(p)))),2),'bias from the extra noise, over error',round(float(np.median(abs(bias['all'][:4])/np.sqrt(V['all'][:4]/len(ids)))),2))
np.savez('../m/bars.npz',V=V['all'],Ve=V['even'],Vo=V['odd'],B=B['all'],d=B['even']-B['odd'],act=act,cal=cal,n=len(ids)); json.dump(rows,open('../m/bars.json','w'))
