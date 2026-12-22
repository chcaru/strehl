"""qf-specks: the dust dots on a published picture's ground: how bright, how large, how near the animal.

    python -I dust.py <picture> <dots csv>

Peak light in nits (any channel, Rec.2020) at full size and at Web size (within 3 Web px), size at a tenth of the peak,
and the distance from each dot to the nearest pixel of the animal (the connected sets over 0.02 nits wider or taller than
40 px)."""
import csv
import sys
import numpy as np
from scipy import ndimage as ndi
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import pic

name, f = sys.argv[1:3]
R = [r for r in csv.DictReader(open(f)) if r['control'] == '0']
mx = pic.nits(pic.CFG[name]['hdr']).max(2)
lab, n = ndi.label(mx > .02, np.ones((3, 3)))
big = np.zeros(n + 1, bool)
for i, s in enumerate(ndi.find_objects(lab)):
    big[i + 1] = max(s[0].stop - s[0].start, s[1].stop - s[1].start) > 40
dist = ndi.distance_transform_edt(~big[lab])
for k in ('dust', 'speck', 'none'):
    q = [r for r in R if r['kind'] == k]
    if not q:
        continue
    p, w = np.array([float(r['peak']) for r in q]), np.array([float(r['web']) for r in q])
    a = np.array([float(r['px']) for r in q])
    d = np.array([dist[int(r['y']), int(r['x'])] for r in q])
    print('%s, %s, %d dots: full size median %.2f, brightest %.1f nits, over 1 nit %d, over 5 nits %d; Web median %.2f, brightest %.1f, over 1 nit %d, over 5 nits %d; pixels over a tenth of the peak median %d (%d to %d); px to the animal median %d, nearest %d, under 50 px %d, under 200 px %d' % (
        name, k, len(q), np.median(p), p.max(), (p > 1).sum(), (p > 5).sum(), np.median(w), w.max(), (w > 1).sum(), (w > 5).sum(), np.median(a), a.min(), a.max(), np.median(d), d.min(), (d < 50).sum(), (d < 200).sum()))
