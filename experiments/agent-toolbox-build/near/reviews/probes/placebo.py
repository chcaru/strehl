"""A control of my own eye on the beetle: places 20 to 39 of the list (not on the author's sheets), shuffled with twenty strong crisp glints that the merge holds."""
from base import *
import json
from bench.grid import Grid, _held, _band, CRISP
w = wide('beetle', 500); g = lost(w, at='grid', most=40)
named = [tuple(p[:4]) for p in g.places[20:40]]
nets = [(i, j) for i in (0, 8) for j in (0, 8)]; x0, y0 = w.where(0, 0); band = _band(g._light); cand = []
for (i, j), d in zip(nets, w._measured['nets', 16]):
    h = _held(band[i:, j:], d.first, d.second, d.weight, 16)[0]; ok = (d.real | d.falls) & d.inside & (h > .85) & (d.crisp >= CRISP)
    cand += [(float(d.top[p, q]), int(x0 + j + q * 16 + 8), int(y0 + i + p * 16 + 8), int(w.numbers[d.pair[p, q]])) for p, q in np.argwhere(ok)]
held = []
bad = np.array([(c[0], c[1]) for c in g.cells])
for s, x, y, p in sorted(cand, reverse=True):
    if len(held) == 20: break
    if np.hypot(*(bad - (x, y)).T).min() >= 24 and all(np.hypot(x - a, y - b) >= 40 for a, b, *_ in held): held.append((x, y, 14, p))
print(len(named), len(held), 'weakest held', round(s), 'named strengths', round(g.places[20].strength), round(g.places[39].strength), flush=True)
some = named + held; o = np.random.default_rng(7).permutation(len(some)); some = [some[k] for k in o]
(OUT / 'placebo-key.json').write_text(json.dumps({'named': [int(k) for k, v in enumerate(o) if v < 20], 'held': [int(k) for k, v in enumerate(o) if v >= 20]}))
whole = np.asarray(w.whole); half = 30; cells = []
cut = lambda v, x, y: np.pad(v, ((half, half), (half, half), (0, 0)))[y - y0:y - y0 + 60, x - x0:x - x0 + 60]
for k, (x, y, r, p) in enumerate(some):
    two = [cut(whole, x, y), cut(w.planes[w.numbers.index(p)], x, y)]; white = max(float(np.quantile(np.stack(two)[..., 1], .99)), 60.); page = np.zeros((248, 556, 3), np.uint8)
    cv2.putText(page, str(k), (6, 40), FACE, .9, (255, 255, 255), 1, cv2.LINE_AA)
    for n, v in enumerate(two):
        c = show(v, white).repeat(4, 0).repeat(4, 1).copy(); cv2.circle(c, (120, 120), 56, (255, 0, 255), 1); page[:240, 60 + n * 248:300 + n * 248] = c
    cells.append(page)
for n in range(0, 40, 10): cv2.imwrite(str(OUT / f'placebo-{n // 10 + 1}.png'), np.hstack([np.vstack(cells[n:n + 5]), np.vstack(cells[n + 5:n + 10])])[..., ::-1])
