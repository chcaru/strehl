"""python crops.py <window> <out.png> <stops> x,y ... : before | after | the shot with the most fine detail; 80 px, 6x"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(3)
sys.path[:0]=[r'C:\strehl-scratch\impl\wt\qf-review-glintnet\scripts', r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\verify', r'C:\strehl-scratch\impl\wt\qf-review-glintnet\experiments\quality-fixes-2026-12-18\qf-hunt2\scripts']
import numpy as np, cv2, held, mat
n,out,st=sys.argv[1:4]; st=float(st); w=held.opened(n); X,Y=w.where(0,0); M=np.array(mat.MATRIX[n if n in ('beetle','dragonfly') else 'scarab'],'f4').T
F=[np.load(f'folds/{n}-{k}.npy',mmap_mode='r') for k in ('off-card-mine','whole-card-mine')]
r=held.ranges(n)
def show(a):
    v=np.clip(np.asarray(a,'f4')/14848@M*2**st,0,1); return (np.where(v<.0031308,12.92*v,1.055*np.maximum(v,1e-9)**(1/2.4)-.055)*255).astype('u1')
rows=[]
for s in sys.argv[4:]:
    x,y=map(int,s.split(',')[:2]); c=np.s_[y-Y-40:y-Y+40,x-X-40:x-X+40]
    if s.count(',')==2: k=w.numbers.index(int(s.split(',')[2]))
    else:
        e=[]
        for k in range(len(w.frames)):
            p=np.asarray(w.planes[k][c][...,1],'f4'); q=(p-cv2.GaussianBlur(p,(0,0),1.2))**2; q=q.reshape(10,8,10,8).mean((1,3)); L=p.reshape(10,8,10,8).mean((1,3)); e.append(np.median(q/np.maximum(L,20)))
        k=int(np.argmax(e))
    big=[cv2.resize(show(v),None,fx=6,fy=6,interpolation=cv2.INTER_NEAREST) for v in (F[0][c],F[1][c],w.planes[k][c])]
    for b,t in zip(big,('%d,%d today'%(x,y),'whole','shot %d'%w.numbers[k])): cv2.putText(b,t,(4,14),0,.5,(255,230,100),1)
    rows.append(np.hstack([np.pad(b,((0,6),(0,6),(0,0))) for b in big]))
cv2.imwrite(out,np.vstack(rows)[...,::-1])
