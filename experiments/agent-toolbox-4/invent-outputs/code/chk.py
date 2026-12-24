import numpy as np,tifffile,cv2
def dep(p):
    with tifffile.TiffFile('G:/strehl-work/qf-c27/masters/'+p+'/result.depth.tif') as t: return [np.rot90(x.asarray()).astype('f4') for x in t.pages]
d,c=dep('cyphogastra-night/ring-floor-hits'); e,f=dep('cyphogastra-crossed/ring-floor-hits'); sm=np.load('depth-cells.npy')
A=cv2.resize(np.array(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/alpha.npy',mmap_mode='r')),(396,594),interpolation=cv2.INTER_AREA)>250
B=cv2.resize(np.load('G:/strehl-work/agent-develop-cyphogastra/m/floor/body4.npy').astype('f4'),(396,594),interpolation=cv2.INTER_AREA)>.99
for n,m in (('body',A&B),('legs, antennae',A&~B)):
    g=m&(c>2); r=np.abs(d-sm)[g]; print(n,'cells',m.sum(),'sure',g.sum(),'| my smooth surface against the file, planes: median %.2f, 90 %% %.2f'%(np.median(r),np.percentile(r,90)))
    h=m&(c>2)&(f>2); q=(d-e)[h]; o=np.median(q); print('   harsh against crossed capture: offset %.2f, |rest| median %.2f, 90 %% %.2f'%(o,np.median(abs(q-o)),np.percentile(abs(q-o),90)))
# the scarab: waist of a glint against the depth file
P=np.load('scarab-planes.npy',mmap_mode='r'); W=np.load('scarab-whole.npy')[...,1]; D,C=dep('green-scarab/ring-floor-hits')
# window upright rect in plane px: lying x 1792..2794, y 1792..2692 of 4752 x 3168 -> upright col=y, row=4752-(x+1)
b=cv2.GaussianBlur(W,(0,0),1.5); big=cv2.dilate(b,np.ones((25,25))); ys,xs=np.nonzero((b==big)&(b>np.percentile(b,97))); q=[]
for y,x in zip(ys,xs):
    if x>560: continue
    s=np.asarray(P[:,max(y-1,0):y+2,max(x-1,0):x+2,1]).astype('f4').mean((1,2)); k=int(s.argmax()); Y=4752-(1792+1002)+y; X=1792+x
    q.append(k-D[Y//8,X//8])
q=np.array(q); print('glints',len(q),'waist minus depth file, planes: median %.1f, half within %.1f'%(np.median(q),np.median(abs(q-np.median(q)))))
s=np.array([np.asarray(P[k,:,:,1]).astype('f4').mean() for k in range(66,182,5)]); print('mean light of the window, plane by plane, highest over lowest %.3f'%(s.max()/s.min()),np.round(s[::4]))
