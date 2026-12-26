"""The searches of truth5.py added up away from the window's cut sides (the author's developed arrays hold today's picture in a band there): added, taken away, back; nearer and farther by over 8.
    python -B sum5.py"""
import sys; sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json,glob,numpy as np
sys.argv=['x']; from lib5 import *
B_={}
for n in ('dragonfly','beetle','scarab'):
    d=(np.asarray(seen(n,'rule','as-developed'))!=np.asarray(seen(n,'today','as-developed'))).any(2); r,c=np.nonzero(d.any(1))[0],np.nonzero(d.any(0))[0]; B_[n]=max(r[0],c[0],d.shape[0]-1-r[-1],d.shape[1]-1-c[-1]); print(n,'today\'s picture in a band of',r[0],c[0],d.shape[0]-1-r[-1],d.shape[1]-1-c[-1])
for f in sorted(glob.glob('truth5-*.json')):
    n=f.split('-')[1]; D=[o for o in json.load(open(f)) if o['cut']>B_[n]+20]; t,b,a,_=D[0]['off']; O=lambda o,k:o['over'][k]
    for k in (b,a): print('%-34s %-18s of %d patches: nearer than today %d, farther %d | added %d, taken away %d'%(f[7:-5],k,len(D),sum(o['off'][k]<o['off'][t]-8 for o in D),sum(o['off'][k]>o['off'][t]+8 for o in D),sum(O(o,k)>25 and O(o,t)<=12 for o in D),sum(O(o,k)<=12 and O(o,t)>25 for o in D)))
    print('     %s against %s: nearer %d (%d px), farther %d (%d px) | back %d: %s | added: %s'%(a,b,sum(o['off'][a]<o['off'][b]-8 for o in D),sum(o['px'] for o in D if o['off'][a]<o['off'][b]-8),sum(o['off'][a]>o['off'][b]+8 for o in D),sum(o['px'] for o in D if o['off'][a]>o['off'][b]+8),sum(O(o,t)>25 and O(o,b)<=12 and O(o,a)>12 for o in D),' '.join('%d,%d'%(o['x'],o['y']) for o in D if O(o,t)>25 and O(o,b)<=12 and O(o,a)>12),' '.join('%d,%d(%d px %+d)'%(o['x'],o['y'],o['px'],O(o,a)) for o in D if O(o,a)>25 and O(o,t)<=12)),flush=True)
