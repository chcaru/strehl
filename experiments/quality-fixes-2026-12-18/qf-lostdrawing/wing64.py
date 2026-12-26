"""The wing by the reviewer's own figures: his square is 64 to 80 px a side, his picture the finished one, his noise that of one px. Every arm so.
The sharp plane stands beside it unfinished, as in his record, so the restoration's sharpening counts for the arm; the merge's own share is given too."""
import places as P
from common import *
from folds import folder, slug
f = folder('dragonfly')
w = opened('dragonfly').wide
x0, y0, _, _ = corner(w)
g = np.ascontiguousarray(np.asarray(w.planes[102])[..., 1])
cutout = lambda a, side, o=0: P.wide_band(np.ascontiguousarray(a[3570 - y0 - o - 80:3570 - y0 - o + 80, 2960 - x0 - o - 80:2960 - x0 - o + 80]))[80 - side // 2:80 + side // 2, 80 - side // 2:80 + side // 2].ravel()
for side in (64, 80):
    r = cutout(g, side)
    print('side', side, 'plane 102 %.1f DN; blurred by 2 px %.2f of it, by 4 px %.2f (must fail 0.8)' % (P.scale(r), *(P.scale(cutout(P.gb(g, s), side)) / P.scale(r) for s in (2., 4.))))
    for a in ('today', 'haze', 'haze from 1', 'pits', 'one exposure', 'no clamp', 'per level', 'bound', 'haze, bound', 'patched today'):
        for kind, k in (('merge', 1), ('finished', 14848)):
            file = f / (slug(a if kind == 'merge' else 'finished ' + a) + '.npy')
            if file.exists():
                b = cutout(np.load(file, mmap_mode='r')[..., 1] * k, side, 256)
                print('   %-14s %-8s %5.1f DN share %.2f slope %.2f alike %.2f' % (a, kind, P.scale(b), P.scale(b) / P.scale(r), P.slope(b, r), P.like(b, r)))
