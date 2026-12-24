"""Can the agent's eye tell a covered place from an untouched one? 12 of each, mixed; the key is not shown."""
import numpy as np,cv2,json,secrets
r=np.random.default_rng(secrets.randbits(32)); a=np.load('cy.npy',mmap_mode='r'); H,W=a.shape[:2]
m=cv2.imread('C:/strehl-scratch/impl/wt/tb4-final/experiments/agent-develop-2026-12-24/cyphogastra/masks/c-finished-drawn.png',0); print(m.shape,(m>127).mean())
k=W/m.shape[1]; n,lab,st,ce=cv2.connectedComponentsWithStats((m>127).astype('uint8'))
lum=cv2.resize((np.asarray(a).max(2)>>8).astype('uint8'),(m.shape[1],m.shape[0]),interpolation=cv2.INTER_AREA)
R=80
ok=[i for i in range(1,n) if st[i,4]*k*k>250 and max(st[i,2],st[i,3])*k<140 and R<ce[i][0]*k<W-R and R<ce[i][1]*k<H-R and lum[int(ce[i][1]),int(ce[i][0])]>5]
print('places fit for it',len(ok)); D=[ (int(ce[i][0]*k),int(ce[i][1]*k)) for i in r.choice(ok,min(12,len(ok)),replace=False)]
far=cv2.dilate((m>0).astype('uint8'),np.ones((int(260/k),)*2,'uint8')); U=[]
# an untouched partner near each drawn place, on skin as bright
for (x,y) in D:
    for t in range(4000):
        q=r.integers(-900,900,2); X,Y=x+int(q[0]),y+int(q[1])
        if not(R<X<W-R and R<Y<H-R): continue
        u,v=int(X/k),int(Y/k)
        if far[v,u] or np.hypot(*q)<250: continue
        l0=lum[int(y/k)-8:int(y/k)+8,int(x/k)-8:int(x/k)+8].mean(); l1=lum[v-8:v+8,u-8:u+8].mean(); mn=(lum[v-20:v+20,u-20:u+20]>3).mean()
        if .75<(l1+4)/(l0+4)<1.33 and mn>.9: U.append((X,Y)); break
L=[(p,1) for p in D]+[(p,0) for p in U]; r.shuffle(L); L=[(tuple(int(v) for v in p),int(z)) for p,z in L]
json.dump(L,open('hunt/blind-KEY.json','w')); cs=[]
for i,((x,y),_) in enumerate(L):
    c=(a[y-R:y+R,x-R:x+R]>>8).astype(np.float32)/255; g=np.percentile(c,99); c=np.clip(c/max(g,.05),0,1)**.8
    c=cv2.resize((c*255).astype('uint8'),(400,400),interpolation=cv2.INTER_CUBIC); cv2.putText(c,str(i+1),(6,24),0,.8,(255,255,255),2); cs.append(cv2.copyMakeBorder(c,3,3,3,3,cv2.BORDER_CONSTANT,value=(90,90,90)))
while len(cs)%4: cs.append(np.zeros_like(cs[0]))
for j in range(0,len(cs),12): cv2.imwrite(f'hunt/blind-{j//12}.jpg',np.vstack([np.hstack(cs[q:q+4]) for q in range(j,min(j+12,len(cs)),4)])[...,::-1],[1,94])
print(len(L))
