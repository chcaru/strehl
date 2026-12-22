"""qf-fringes: native crops, one display transform (Rec.2020 to sRGB, white at 203 nits). python -I crops.py <out.png> <size> <zoom> <cols> label=<avif>@x,y ...
A linear master (.tiff) is shown with one gain for the whole crop sheet: 4 times linear light, clipped, sRGB curve."""
import sys, pathlib; sys.path.insert(0, str(pathlib.Path(__file__).parent))
import numpy as np, fr
n, z, co = map(int, sys.argv[2:5]); A = {}; P = []; L = []
for s in sys.argv[5:]:
    l, r = s.split('=', 1); p, o = r.rsplit('@', 1); x, y = map(int, o.split(','))
    if p not in A: A.clear(); A[p] = fr.master(p) if p.endswith('.tiff') else fr.avif(p)
    v = np.ascontiguousarray(A[p][y:y + n, x:x + n]); P.append(fr.srgb8(4 * v) if p.endswith('.tiff') else fr.show_nits(v)); L.append('%s (%d,%d)' % (l, x, y))
fr.sheet(P, L, sys.argv[1], z, co)
