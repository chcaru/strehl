import csv,json,numpy as np,cv2,tifffile
k=json.load(open('hunt/KEY-do-not-open.json'))['faults']; f=list(csv.DictReader(open('hunt/found-full.csv')))
a=np.load('cy.npy',mmap_mode='r'); m=tifffile.memmap('G:/strehl-work/qf-c27/masters/cyphogastra-night/ring-floor-hits/master.tiff',mode='r')
H0,W0=m.shape[:2]
def master(x,y,r): # upright = rot90(m): up[y,x]=m[x, W0-1-y]
    x+=100;y+=604
    c=np.zeros((2*r,2*r,3),np.float32); xs=np.arange(x-r,x+r); ys=W0-1-np.arange(y-r,y+r)
    ok=(xs>=0)&(xs<H0); sub=m[max(x-r,0):x+r][:, ys.min():ys.max()+1]; sub=np.asarray(sub)[:,::-1].transpose(1,0,2)
    c[:sub.shape[0],:sub.shape[1]]=sub; return c
r=100; cells=[]
i=0
for g in f:
    x,y=int(g['x']),int(g['y'])
    if any(np.hypot(x-q['x'],y-q['y'])<max(60,q['size']) for q in k): continue
    A=(a[y-r:y+r,x-r:x+r]>>8).astype('uint8'); B=master(x,y,r)
    B=np.clip(B*8,0,None); B=(np.clip(B/(1+B*.6),0,1)**(1/2.2)*255).astype('uint8')
    p=np.hstack([A,np.zeros((2*r,4,3),'uint8'),B]); p=cv2.resize(p,None,fx=1.45,fy=1.45,interpolation=cv2.INTER_CUBIC)
    i+=1; t=np.zeros((22,p.shape[1],3),'uint8'); cv2.putText(t,f"{i}  {x},{y} {g['what']}",(4,16),0,.48,(255,255,255),1,cv2.LINE_AA)
    cells.append(np.vstack([t,p,np.zeros((6,p.shape[1],3),'uint8')]))
while len(cells)%3: cells.append(np.zeros_like(cells[0]))
pad=np.zeros((cells[0].shape[0],8,3),'uint8')
rows=[np.hstack([cells[j],pad,cells[j+1],pad,cells[j+2]]) for j in range(0,len(cells),3)]
cv2.imwrite('hunt/others-1.jpg',np.vstack(rows[:4])[...,::-1],[1,93]); cv2.imwrite('hunt/others-2.jpg',np.vstack(rows[4:])[...,::-1],[1,93]); print(i)
