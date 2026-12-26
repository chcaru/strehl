"""Round 4 against round 3 and against today at the patches of truth5.py: nearer or farther from the sharp plane by over 8 of 255; the same without the spent places (40 px)."""
import sys; sys.path.insert(0,r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import json,glob,numpy as np
sys.argv=['x']; from blind5 import spent
S=spent()
for f in sorted(glob.glob('truth5-*.json')):
    d=json.load(open(f)); k=list(d[0]['off'])
    for word,D in (('all',d),('unspent',[o for o in d if np.hypot(S[:,0]-o['x'],S[:,1]-o['y']).min()>40])):
        s=[]
        for a,b in ((k[2],k[1]),(k[2],k[0]),(k[1],k[0])): q=np.array([o['off'][a]-o['off'][b] for o in D]) if D else np.zeros(0); px=np.array([o['px'] for o in D]); s.append('%s against %s: nearer %d (%d px), farther %d (%d px)'%(a,b,(q<-8).sum(),px[q<-8].sum() if len(q) else 0,(q>8).sum(),px[q>8].sum() if len(q) else 0))
        print(f[7:-5],word,len(D),'|',' | '.join(s))
