"""G. The rule with room against round 3: the joined areas over the clip of broad5.py, light of the one over the other; the glints; and how many px differ as shown."""
import json; import sys; from lib5 import *
lib3.A=R5/'fin'
for s in ('roomy','roomy, no layer','bounded','bounded, no layer'): lib3.SLUG[s]=s.replace(', ','-').replace(' ','-')
D=json.loads(pathlib.Path('broad5.json').read_text())
for n in ('beetle','dragonfly','scarab'):
    x0,y0,*_=frame(n)
    for tail in ('',', no layer'):
        r=np.ascontiguousarray(arm(n,'rule'+tail)[...,1]).astype('f4'); lab,m=nd.label(np.asarray(arm(n,'rule')[...,1])>1)
        for a in ('roomy','bounded'):
            v=np.ascontiguousarray(arm(n,a+tail)[...,1]).astype('f4'); ids=[i for i in np.nonzero(np.bincount(lab.ravel())>=150)[0] if i]; q=np.array(nd.sum(v,lab,ids))/np.array(nd.sum(r,lab,ids)); g=np.abs(np.asarray(seen(n,a+tail,'as-developed')).astype('i2')-seen(n,'rule'+tail,'as-developed')).max(2)[130:-130,130:-130]
            print('%s %s%s: %d areas, light over round 3\'s from %.3f to %.3f, under 0.95 at %d | px off round 3 by over 25 of 255: %d'%(n,a,tail,len(ids),q.min(),q.max(),(q<.95).sum(),(g>25).sum()),flush=True)
