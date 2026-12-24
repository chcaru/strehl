from gain import *; from two import dense; import json, sys
from made import light
a=.6; us=[(-a,0),(0,0),(a,0)]
def ratio(V,z,r,k0,x,y,across=True):
    e=[energy(v,z,r,u,k0,across=across)[y,x] for v,u in zip(V,us)]; return .5*np.log2((e[2]+1)/(e[0]+1)),e[1]
def say(name,t,m,p):
    print(name,'glints',len(t),'r %.3f slope %.2f rms error %.2f stops; another glint r %.2f'%(np.corrcoef(t,m)[0,1],np.polyfit(t,m,1)[0],np.sqrt(((t-m)**2).mean()),np.corrcoef(t[p],m)[0,1]),flush=True)
rng=np.random.default_rng(0)
V=np.load('../m/made-linear.npy'); g=[q for q in json.load(open('../m/made.json')) if 40<q['x']<472 and 40<q['y']<472]; z=np.load('../m/made-z.npy'); zd=dense(*z); x,y=(np.array([int(round(q[k])) for q in g]) for k in 'xy'); t=np.array([np.log2(light(q,(a,0))/max(light(q,(-a,0)),.05)) for q in g]); s=np.abs(t)<3
for ac in (True,False): m,_=ratio(V,zd,.42,70.,x,y,ac); say('made scene, '+('sideways' if ac else 'UP AND DOWN (the law: no left and right here)'),t[s],m[s],rng.permutation(s.sum())); print('   even glints rms %.3f stops'%np.sqrt((m[[q['a']==[0,0] for q in g]]**2).mean()))
P=json.load(open('../m/plac.json')); x,y=np.array(P['x']),np.array(P['y']); o=(x>40)&(x<440)&(y>40)&(y<440); x,y=x[o],y[o]; ax=np.array(P['ax'])[o]; t=np.log2((1+a*ax)/(1-a*ax)); 
zd=cv2.medianBlur(np.load('../m/scar-zd.npy')[P['y0']:P['y0']+480,P['x0']:P['x0']+480],5); zs=np.arange(100,151,5); ws=np.ones(len(zs))/len(zs)
R=np.load('../m/scar-first.npy')[...,1]; k0r=float(np.median(np.load('../m/scar-z.npy')[0][np.load('../m/scar-z.npy')[1]>.5])); 
Q=[linear(np.load(f'../m/plac{i}.npy',mmap_mode='r'),.42,130.,us,zs,ws) for i in (0,1)]; np.save('../m/plac-linear.npy',np.array(Q))
yy=np.load('../m/scar-zd.npy')
for ac in (True,False):
    m0,e=ratio(Q[0],zd,.42,130.,x,y,ac); m1,_=ratio(Q[1],zd,.42,130.,x,y,ac); mr,_=ratio(R,yy,.42,k0r,x+P['x0'],y+P['y0'],ac); n='sideways' if ac else 'up and down'
    print(n,'| MATTE scarab: spread of right over left %.3f stops (median size %.3f, 9 of 10 under %.2f)'%(m0.std(),np.median(abs(m0)),np.percentile(abs(m0),90))); say(n+' | matte scarab with planted light',t,m1,rng.permutation(len(t))); say(n+' | planted, less the matte run',t,m1-m0,rng.permutation(len(t)))
    print(n,'| THE REAL scarab, the same %d glints: spread %.3f stops (median size %.3f, 9 of 10 under %.2f)'%(len(x),mr.std(),np.median(abs(mr)),np.percentile(abs(mr),90)),'against the matte run r %.2f'%np.corrcoef(mr,m0)[0,1])
