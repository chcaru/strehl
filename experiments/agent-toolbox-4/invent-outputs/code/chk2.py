import numpy as np,tifffile,cv2
P=np.load('scarab-planes.npy',mmap_mode='r'); W=np.load('scarab-whole.npy')[...,1]
with tifffile.TiffFile('G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hits/result.depth.tif') as t: D,C=[np.rot90(x.asarray()).astype('f4') for x in t.pages]
E=[]
for k in range(182):
    g=np.log(np.maximum(np.minimum(np.asarray(P[k,:,:560,1]).astype('f4'),65000),20)); l=g-cv2.GaussianBlur(g,(0,0),1.5); E.append(cv2.resize(l*l,(70,125),interpolation=cv2.INTER_AREA))
E=np.array(E); k=E.argmax(0)
# cells of the window: 8 plane px; window origin upright col 1792 (cell 224), row 1958 (cell 244.75)
best=None
sub=D[245:245+125,224:294]; 
E2=[]
q=(k-sub)[sub>0]; print('texture (log light) sharpest plane minus depth file: median',np.median(q),'half within',np.median(abs(q-np.median(q))))
b=cv2.GaussianBlur(W,(0,0),1.5); big=cv2.dilate(b,np.ones((25,25))); ys,xs=np.nonzero((b==big)&(b>np.percentile(b,97))); r=[];r2=[]
for y,x in zip(ys,xs):
    if x<555 and y<995:
        s=np.asarray(P[:,max(y-1,0):y+2,max(x-1,0):x+2,1]).astype('f4').mean((1,2)); a=int(s.argmax()); r.append(a-k[min(y//8,124),min(x//8,69)]); 
        yy,xx=np.mgrid[max(y//8-3,0):min(y//8+4,125),max(x//8-3,0):min(x//8+4,70)]; r2.append(a-np.median(k[yy,xx]))
r=np.array(r2); print('glint waist minus sharpest texture round it: n',len(r),'median',np.median(r),'quartiles',np.percentile(r,[25,75]))
# control for the harsh/crossed agreement
def dep(p):
    with tifffile.TiffFile('G:/strehl-work/qf-c27/masters/'+p+'/result.depth.tif') as t: return [np.rot90(x.asarray()).astype('f4') for x in t.pages]
d,c=dep('cyphogastra-night/ring-floor-hits'); e,f=dep('cyphogastra-crossed/ring-floor-hits')
A=cv2.resize(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/body4.npy').astype('f4'),(396,594),interpolation=cv2.INTER_AREA)>.99
for s in (0,2,4,8):
    m=A&np.roll(A,s,1); q=(d-np.roll(e,s,1))[m]; print('crossed map moved by',s*16,'px: median difference %.2f planes'%np.median(abs(q-np.median(q))))
m=[np.minimum(np.asarray(P[k,:,:,1]).astype('f4'),65000).mean() for k in range(66,182,5)]; print('mean light, highest over lowest %.3f'%(max(m)/min(m)))
