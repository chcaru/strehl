"""mapread.py: what the map did, from outputs already on disk."""
import numpy as np
from jobs import D,S
W=H=1408; g=[4,1,2,11]; rd=lambda n:np.fromfile(S/'out'/f'M-dfly-{n}.f32',np.float32).reshape(12,H,W)[g].mean(0)
A=rd('none'); d=D['dfly'][0]
sharp={'D1':(698,367,56),'D2':(1221,450,None)}
T={n:rd(n) for n in ('tool_0.03_32_512_64_768_512','tool_0.03_0_512_64_768_512','tool_0.01_32_512_64_768_512')}
for n,(x,y,j) in sharp.items():
    s=np.s_[y-4:y+5,x-4:x+5]; print(n,'today %.0f'%A[s].mean(),' '.join('%s %.0f'%(k[5:12],v[s].mean()) for k,v in T.items()),'' if j is None else 'plane %d %.0f'%(j,np.fromfile(f'{d}/p2-f{j:03d}-r0.f32',np.float32,count=12*W*H).reshape(12,H,W)[g].mean(0)[s].mean()))
yy,xx=np.mgrid[:H,:W]; dist=np.maximum(np.maximum(512-xx,xx-1279),np.maximum(64-yy,yy-575))
def fine(a): q=a[1:-1,1:-1]-(a[:-2,1:-1]+a[2:,1:-1]+a[1:-1,:-2]+a[1:-1,2:])/4; e=q*q; h=e.shape[0]//8*8; return np.sqrt(e[:h,:h].reshape(h//8,8,h//8,8).mean((1,3)))
for k,v in T.items():
    e=np.abs(v-A); print(k,'outside the region, DN at 99 % / greatest:',' '.join('%d-%d: %.1f/%.0f'%(a,b,np.percentile(e[(dist>a)&(dist<=b)],99),e[(dist>a)&(dist<=b)].max()) for a,b in ((0,16),(16,64),(64,128),(128,256))))
    f0,f1=fine(A),fine(v); ins=np.s_[(64+40)//8:(575-40)//8,(512+40)//8:(1279-40)//8]; r=f1[ins]/np.maximum(f0[ins],1); print('   fine contrast in the region: lower by over 10 %% at %.0f %% of blocks, by over half at %.1f %%'%(100*(r<.9).mean(),100*(r<.5).mean()))
for r in ('0-20','30-30'):
    z,a=rd('zero_'+r),rd('absent_'+r); e=np.abs(z-a); c=np.abs(a-A)
    print('planes',r,'at nothing against never folded: over 1 DN at %.2f %%, over 5 %% of light at %.2f %%, 99 %% %.1f DN, greatest %.0f | taking them out changes the picture over 1 DN at %.2f %%, 99 %% %.1f, greatest %.0f'%(100*(e>1).mean(),100*(e/(a+8)>.05).mean(),np.percentile(e,99),e.max(),100*(c>1).mean(),np.percentile(c,99),c.max()))
    m=c>5; print('   where they mattered (over 5 DN, %.2f %%): share of the effect the map gives, median %.2f; left over 5 DN at %.1f %% of those'%(100*m.mean(),np.median(((A-z)/np.where(m,A-a,1))[m]),100*(e[m]>5).mean()))
