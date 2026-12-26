import json,numpy as np
P=json.load(open('G:/strehl-work/qf-glintshape/ref/cross.json')); T=json.load(open('../out/cross-x5.json')); n=0
for k,p in enumerate(P):
    y,x=p['floor']; b=[(o['plane'],o['glint'],o['s']) for o in T if abs(o['plane']-(p['plane']-p['nearer']))<=3 and np.hypot(o['at'][0]-y,o['at'][1]-x)<=16 and min(abs(o['way']*7.5-np.degrees(p['angle'])%180),180-abs(o['way']*7.5-np.degrees(p['angle'])%180))<=12 and (o['sign']>0)==(p['light']>1000)]; n+=bool(b); print(k,'lit' if p['light']>1000 else 'dark','plane',p['plane']-p['nearer'],'glint',p['plane'],'->',b)
print('found',n,'of 12')
