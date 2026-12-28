import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import numpy as np, json, cv2
T='G:/strehl-work/tb-outline/'; B=json.load(open('C:/strehl-scratch/impl/wt/tb-review-outline/experiments/agent-toolbox-build/outline/bites.json'))
K='C:/strehl-scratch/impl/wt/tb-review-outline/finishes/%s/chosen/shown.png'
for n in ('scarab','beetle'):
    new=np.load(f'body-{n}-master.npy',mmap_mode='r'); old=np.load(T+f'measured/{n}-master.npy',mmap_mode='r'); th=np.load(T+f'measured-2/{n}-master.npy',mmap_mode='r')
    print(n,'same as the author keeps now',np.array_equal(np.asarray(new)>0,np.asarray(th)>0))
    sh=cv2.imread(K%{'scarab':'green-scarab-a2','beetle':'black-jewel-beetle-b-deep'}[n],-1)
    L=np.load(f'lit-{n}-master.npz')['lit']; left=gone=0; pa=pb=0
    for b in B[n]:
        x,y,w,h=b['box']; c=np.s_[y:y+h,x:x+w]; s=sh[c]>0
        o=(np.asarray(old[c])==0)&s; q=(np.asarray(new[c])==0)&s
        # the bite itself: old's connected hole nearest the middle
        k,lab,st,_=cv2.connectedComponentsWithStats(o.astype(np.uint8)); i=1+st[1:,4].argmax() if k>1 else 0; bit=lab==i if i else o
        share=q[bit].mean() if bit.any() else 0; still=share>.25; left+=still; pa+=bit.sum(); pb+=(q&bit).sum()
        l=L[c].astype(np.float32); r=np.asarray(new[max(y-40,0):y+h+40,max(x-40,0):x+w+40])>0
        print(f"  {b['x']},{b['y']} was {bit.sum()} now {(q&bit).sum()} {'STILL' if still else ''} light median {np.median(l[bit]):.0f} top tenth {np.percentile(l[bit],90):.0f}, still out: median {np.median(l[q&bit]) if (q&bit).any() else 0:.0f}")
    print(n,'bites',len(B[n]),'still',left,'px',pa,pb)
    old=np.asarray(old)>0; new=np.asarray(new)>0
    for nm,d in (('lost since round one',old&~new&(cv2.distanceTransform((~new).astype(np.uint8),cv2.DIST_L2,5)>2.3)),('gained',new&~old&(cv2.distanceTransform((~old).astype(np.uint8),cv2.DIST_L2,5)>2.3))):
        k,lab,st,mid=cv2.connectedComponentsWithStats(d.astype(np.uint8),connectivity=8); ii=[i for i in range(1,k) if st[i,4]>=20]; print(' ',nm,int(d.sum()),'px',[(int(mid[i][0]),int(mid[i][1]),int(st[i,4])) for i in sorted(ii,key=lambda i:-st[i,4])][:60])
    a,z=json.load(open(f'first-{n}.json')),json.load(open(f'line1-{n}-master.json'))
    for kind in ('beyond','missing'):
        P=[r for r in a if r['kind']==kind]; Q=[r for r in z if r['kind']==kind]
        def near(r,S): return any(abs(r['x']-s['x'])<=max(r['box'][2],s['box'][2])/2+6 and abs(r['y']-s['y'])<=max(r['box'][3],s['box'][3])/2+6 for s in S)
        print(' ',kind,'new',[(r['x'],r['y'],r['px']) for r in Q if not near(r,P)],'gone',len([r for r in P if not near(r,Q)]))
