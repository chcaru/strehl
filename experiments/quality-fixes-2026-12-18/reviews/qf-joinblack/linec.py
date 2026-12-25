"""Question 7: what keeps its bits, from the strips of the scarab's plane; and whether the long exposure reads true beside another colour's clip (question 1 of the own-clip form)."""
from mine import *
from scipy import ndimage
from strips import strips
guard()
full=strips('scarab',126)
far=same=n1=s1=touched=0
moved=[]
for c in range(3):
    t,m,n=full('off','joined',c),full('long','joined',c),full('off','near',c,'u1')
    e=t.view('<u4')==m.view('<u4')
    far+=(n==0).sum(); same+=(e&(n==0)).sum(); n1+=(n%2==0).sum(); s1+=(e&(n%2==0)).sum(); touched+=(~e).sum()
    if c==1:
        # by a rule of this review's own: px of green light over 12,000 DN in today's plane, and the distance to the nearest
        d=ndimage.distance_transform_edt(np.maximum(t,m)<11000); print('changed green px: %d; greatest distance from green light over 11,000 DN %.1f px; 99.9 %% within %.1f'%((~e).sum(),d[~e].max(),np.percentile(d[~e],99.9)))
print('bits: further than 4 px from any sample on the ramp %d of %d the same; further than 4 px from a clipped one %.4f %%; changed in all %d (%.3f %% of the plane)'%(same,far,100*s1/n1,touched,100*touched/(3*full('off','near',1,'u1').size)))
MINE='G:/strehl-work/qf-review-joinblack/out/'
S=np.zeros((3,3))
for f,k in ((MINE+'r1',126),(MINE+'r2',126),('s126',126)):
    P=Place(f,k)
    at=(P.sixteen_own<BLACK+.75*FULL)&(P.four>=PIN)&(P.pinned16)
    for c in range(3):
        q=at&(np.array([s[2] for s in P.sites])==c)[:,None,None]
        S[c]+=[P.long_bare[q].sum(),P.ratio*P.short_bare[q].sum(),(P.ratio**2*noise(P.short_bare[q])**2).sum()]
for c in range(3): print('beside another colour\'s clip, %s: the shorter exposure over the long one, sums: %.3f (noise about %.3f)'%('RGB'[c],S[c,1]/S[c,0],np.sqrt(S[c,2])/S[c,0]))
# plane 126 of the mended window against the strips
import json
W=json.load(open('G:/strehl-work/qf-joinblack/judge/store/scarab-long/window.json')); x,y,w,h=W['rect']; fr=[f for f in W['frames'] if f['plane']==126][0]
N=w*h
sites=json.load(open(OUT/'wscarab-off-0/shots.json'))['joined']['sites']
ok=0
with open('G:/strehl-work/qf-joinblack/judge/store/scarab-long/planes.bin','rb') as f:
    for p,(at,listed,_) in enumerate(fr['blocks'][:12]):
        f.seek(at)
        if listed>N: v=np.frombuffer(f.read(4*N),'<f4')
        else:
            b=f.read(2*N+8*listed); v=np.frombuffer(b,'<u2',N).astype('<f4').copy(); v[np.frombuffer(b,'<u4',listed,2*N)]=np.frombuffer(b,'<f4',listed,2*N+4*listed)
        dx,dy,c=sites[p]
        big=full('long','joined',c)[dy::2,dx::2][y:y+h,x:x+w]
        ok+=np.array_equal(big,v.reshape(h,w))
print('plane 126 of the mended window: %d of 12 site planes the strips\' own'%ok)
print('peak %.2f GB'%guard.peak)
