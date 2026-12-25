"""ask-shots.py SIZE x,y [x,y ...]: asks `lost` for places outside the kept window, one at a time under the PC's lock, against the master
of A2, and keeps the four pictures (shot before, sharpest shot, shot after, master) as shots/X-Y.npz. The capture's folder and
the placement map are read from the master's own record and are never printed."""
import json, os, sys, numpy as np
sys.path.insert(0, 'scripts')
from bench import lost, render
M = 'G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hits/'
OUT = 'G:/strehl-work/qf-scarabfaults/shots/'
os.makedirs(OUT, exist_ok=True)
run = json.load(open(M + 'run.json'))
SIZE = int(sys.argv[1])
places = [tuple(map(int, p.split(','))) for p in sys.argv[2:]]
for x, y in places:
    f = OUT + '%d-%d.npz' % (x, y)
    if os.path.exists(f): continue
    try:
        with render.held('scarabfaults shots', need=10): a = lost(run['capture'], (x, y), size=SIZE, master=M + 'master.tiff', map=run['map'], turn=1)
    except Exception as e: print(x, y, 'REFUSED', type(e).__name__, str(e).replace(run['capture'], '<capture>')[:300], flush=True); continue
    np.savez_compressed(f, kept=a.kept, agree=a.agree, control=a.control, sharpest=a.sharpest, answer=a.answer, sharp=a.sharp, holes=np.array(a.holes, float), **a.arrays)
    print('%d,%d %s kept %.2f agree %.2f control %.2f sharp at %s, holes %d' % (x, y, a.answer, a.kept, a.agree, a.control, a.sharp, len(a.holes)), flush=True)
