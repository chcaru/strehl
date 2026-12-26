"""Question 6, the positive control at the places no switch brings back: today's merge of the 25 planes round the sharp one, and of 9.
    python -B restonly.py <subject> x,y,plane ...      square of 32 px, green, 1 to 4 px; plane 0 = the square's best"""
import places as P
from common import *
from folds import folder
name, *places = sys.argv[1:]
z, w = np.load(folder(name) / 'squares.npz'), opened(name)
for p in places:
    x, y, k = map(int, p.split(','))
    if not k:
        k = int(w.numbers[z['best'][(z['x'] == x) & (z['y'] == y)][0]])
    r = P.wide_band(cut((s := Piece(w, x, y, 60, {k})), s.planes[0], x, y, 48)[..., 1].copy())[32:64, 32:64].ravel()
    out = []
    for far in (4, 12, 400):
        q = Piece(w, x, y, 700, set(range(k - far, k + far + 1)))
        m = R.Merge(q, {})
        t, lo, hi = (cut(q, a, x, y, 48)[..., 1].copy() for a in (m.shown(q, m.total(m.levels)), m.shown(q, m.low), m.shown(q, m.high)))
        b = P.wide_band(np.clip(t, lo, hi))[32:64, 32:64].ravel()
        out.append('%s planes %.2f/%.2f clamp lifts %.2f' % ('all' if far > 99 else 2 * far + 1, P.scale(b) / P.scale(r), P.like(b, r), (t < lo)[32:64, 32:64].mean()))
        del m, q
    print(name, x, y, 'plane', k, '|', ' | '.join(out), flush=True)
