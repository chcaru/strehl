import sys; sys.argv[0]='x'
from held import *
import bench
for n in sys.argv[1:]:
    w=opened(n); a,b=(np.load(R/'folds'/f'{n}-{k}-card-mine.npy') for k in ('off','whole')); print('=====',n); p=bench.price(w,a,b); print(p,flush=True)
    d=np.abs(a-b).max(-1); L=np.maximum(cv2.GaussianBlur(a,(0,0),2).max(-1),30)
    # my own dark/light cells: 4 px averages that move by over 10 % of the light and 10 DN
    q=lambda v:cv2.blur(v,(4,4)); m=(q(b)-q(a)); rel=m/np.maximum(q(a),30); f=(np.abs(rel)>.1)&(np.abs(m)>10)
    print('4 px means that moved by over 10 %% and 10 DN: brighter %d px, darker %d px of %d; px moved by over 10 DN %.2f %%'%((f&(m>0)).any(-1).sum(),(f&(m<0)).any(-1).sum(),d.size,100*(d>10).mean()))
    X,Y=w.where(0,0); z=np.where(f.any(-1),np.abs(m).max(-1)/np.maximum(q(a).max(-1),30),0); l,c,st,mid=cv2.connectedComponentsWithStats((z>0).astype('u1'))
    for i in st[1:,4].argsort()[::-1][:6]: g=c==i+1; print('   %d,%d %d px, mean %+.0f DN on %.0f'%(X+mid[i+1][0],Y+mid[i+1][1],st[i+1,4],m[g].mean(),a[g].mean()))
    # colour of tops: over white
    t=a.max(-1)>14848; print('glint tops: %d px, mean light %.1f -> %.1f DN, share of red/blue to green %.4f %.4f -> %.4f %.4f'%(t.sum(),a[t].mean(),b[t].mean(),a[t][:,0].sum()/a[t][:,1].sum(),a[t][:,2].sum()/a[t][:,1].sum(),b[t][:,0].sum()/b[t][:,1].sum(),b[t][:,2].sum()/b[t][:,1].sum()))
