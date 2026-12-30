"""(1) How deep does the first read's sum lie under all planes in the blot, colour by colour, without its clamp? (2) Where is the third file px for px the second-read file, and what has it at the known places?"""
import sys; sys.dont_write_bytecode=True
sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, cv2, tifffile
AT=(3328,2816); P='G:/strehl-work/qf-k1/'
z=np.load(P+'p1/sum-1.npz'); print('kept',{k:z[k].shape for k in z.files})
su=z[z.files[0]] if len(z.files)==1 else z['light'] if 'light' in z.files else z[[k for k in z.files if z[k].ndim==3][0]]
low=np.load(P+'p1/low.npy',mmap_mode='r'); pair=np.load(P+'p3/pair.npy',mmap_mode='r')
free=np.load('G:/strehl-work/qf-strayplanes/d1/free-2.npy',mmap_mode='r')
a2=np.load(P+'p3/arm-M.npz')['light']; a1=np.load('G:/strehl-work/qf-strayplanes/d1/arm-1.npz')['light']
i,j=np.mgrid[:80,:80]-40
for n,x,y,r in(('row 1',5274,3954,25),('second spot',3981,3614,12)):
    s=np.s_[y-AT[1]-40:y-AT[1]+40,x-AT[0]-40:x-AT[0]+40]
    v=np.asarray(free[s],np.float32)/257; on=((v[...,0]+v[...,2])/2-v[...,1]>50)&(np.hypot(i,j)<=r)
    m=lambda q:np.median(np.asarray(q[s],np.float32)[on],0).round(1).tolist()
    d=(np.asarray(su[s],np.float32)-np.asarray(low[s],np.float32))[on]
    green=np.abs(a2[s][...,1]-low[s][...,1])[on]<=.001
    print(n,int(on.sum()),'px, green at the least in arm 2 at',int(green.sum()),'| least',m(low),'arm 1 without its clamp',m(su),'arm 1',m(a1),'arm 2',m(a2),'pair',m(pair))
    print('   the sum less the least of all planes, 10 50 90 in 100, by colour',np.percentile(d,(10,50,90),axis=0).round(0).tolist(),'share under it',(d<0).mean(0).round(2).tolist())
def mm(f):
    with tifffile.TiffFile(f) as t:
        p=t.pages[0]; print(f.split('/')[-1],p.shape,p.dtype,'plain' if p.is_memmappable else 'NOT plain'); return np.memmap(f,p.dtype.newbyteorder(t.byteorder),'r',p.dataoffsets[0],p.shape)
T=mm('G:/strehl-work/tb-finish2/final/sternocera-b-deep-newer-merge.tif'); S=mm('G:/strehl-work/finals-2026-12-26-second-read/sternocera-b-deep.tiff'); C=mm('G:/strehl-work/finals-2026-12-26/sternocera-b-deep.tiff')
if T.shape==S.shape:
    tot=np.zeros(6)
    for k in range(0,T.shape[0],256):
        t,s,c=(np.asarray(q[k:k+256,:,:3],np.int32) for q in(T,S,C)); d,e=np.abs(t-s).max(-1),np.abs(t-c).max(-1); lit=s.max(-1)>16*257
        tot+=[(d==0).sum(),d.size,((d>2*257)&lit).sum(),lit.sum(),(e==0).sum(),((e>2*257)&lit).sum()]
    print('the third file is the second-read file to the bit at',round(tot[0]/tot[1],3),'; lit px off it by over 2 steps',round(tot[2]/tot[3],4),'| the chosen file to the bit at',round(tot[4]/tot[1],3),'; lit px off by over 2 steps',round(tot[5]/tot[3],4))
    for n,x,y in(('blot',5274,3954),('second spot',3981,3614),('3026,1533',3026,1533),('4539,3147',4539,3147),('2995,1508',2995,1508),('3644,3802',3644,3802),('3618,3520',3618,3520)):
        q=np.s_[y-40:y+40,x-40:x+40]; at=np.hypot(i,j)<=30; t,s,c=(np.asarray(v[q],np.float32)[...,:3]/257 for v in(T,S,C))
        pk=lambda v:int((((v[...,0]+v[...,2])/2-v[...,1]>50)&(np.hypot(i,j)<=25)).sum())
        print('  ',n.ljust(12),'within 30 px off by over 2 steps: the second-read file',round(float((np.abs(t-s).max(-1)>2)[at].mean()),3),'the chosen file',round(float((np.abs(t-c).max(-1)>2)[at].mean()),3),'| pink px third, second, chosen',pk(t),pk(s),pk(c))
    def edge(V):
        cut=lambda x,y:np.asarray(V[y-80:y+80,x-80:x+80,:3],np.float32)/257
        v=cut(3618,3520); m=cv2.blur(np.median(v[:,65:91].reshape(160,-1,3),1).mean(1),(1,3))[:,0]; p=max(float(m[k+5]-m[k]) for k in range(44,64))
        v=cut(3644,3802); m=cv2.blur(np.median(v[60:106],0).mean(1),(1,3))[:,0]; return round(p,1),round(max(float(m[k]-m[k+5]) for k in range(82,100)),1)
    print('edge of the halos, rows 6 and 5: third',edge(T),'second',edge(S),'chosen',edge(C))
