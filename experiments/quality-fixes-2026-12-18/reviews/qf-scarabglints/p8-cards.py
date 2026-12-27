"""Which cards of the second deck show a px of the mask at all? Card square taken as 80 px."""
from rv import *
box = {}
for n in NAMES:
    w, (x0, y0), F, c = his(n); box[n] = (x0, y0, np.load(R / f'out/maskF-{n}.npy'))
for l in (R / 'p8-count.log').read_text(encoding='utf-8', errors='replace').splitlines():
    if l.startswith("{'n'"):
        q = eval(l)
        if q['kind'] in ('largest', 'by lot', 'picked') and not q['check']:
            s = {n: int((m[max(q['y'] - y0 - 40, 0):max(q['y'] - y0 + 40, 0), max(q['x'] - x0 - 40, 0):max(q['x'] - x0 + 40, 0)] > 0).sum()) for n, (x0, y0, m) in box.items()}; print(q['kind'], q['n'], q['x'], q['y'], {k: v for k, v in s.items() if v})
