"""A beetle in scratches for a hand compass, on one sheet of A4: the centres are pricked, the arcs are scratched. `test` reads the
drawn arcs back with two eyes; `a_slip` is the same with the needle 0.3 mm off, as a hand does it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402
from grooves import grooves, seen                                                       # noqa: E402

G = kit.given(__file__, arcs=170, deepest=24.)
P = kit.picture(G.master, G.turn, px=2400)
A = kit.animal(P, G.outline)
D = kit.height(*kit.depth(G.depth, G.turn, P), A, A.shape)
y0, y1, x0, x1 = kit.box(A, 0)
V, A, D = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1], D[y0:y1, x0:x1]
mm = min(168 / V.shape[0], 118 / V.shape[1])                                   # a pixel on the paper: arcs reach far past the animal
solid = cv2.morphologyEx((A > .5).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
rim = max(cv2.findContours(solid, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)[0], key=len)[:, 0].astype(float)


def walk(line, n):
    s = np.r_[0, np.cumsum(np.hypot(*np.diff(line, axis=0).T))]
    u = np.linspace(0, s[-1], n)
    return np.c_[np.interp(u, s, line[:, 0]), np.interp(u, s, line[:, 1])]


q = [walk(rim, int(G.arcs * .75))]
if G.places:                                                                   # lines that somebody named: a seam, the rim of a shield
    for line in kit.places(G.places, []).values():
        if line.ndim == 2 and len(line) > 1:
            q.append(walk(line / P.step - (x0, y0), 14))
else:                                                                          # without them: the strongest lights inside
    L = kit.soft(kit.level(V), 6) * (cv2.erode(solid, np.ones((41, 41), np.uint8)) > 0)
    for _ in range(int(G.arcs * .3)):
        i, j = np.unravel_index(L.argmax(), L.shape)
        if L[i, j] <= 0:
            break
        q.append(np.array([[j, i]], float))
        cv2.circle(L, (int(j), int(i)), int(7 / mm), 0, -1)
kept = []
for p in np.concatenate(q):                                                    # two arcs from places closer than 2.2 mm help nobody
    if all(np.hypot(*(p - k)) * mm > 2.2 for k in kept):
        kept.append(p)
q, r = np.array(kept), 6
inside = cv2.erode(solid, np.ones((3, 3), np.uint8)).astype(np.float32)
w = kit.soft(inside, r)
z = (kit.soft(D * inside, r) / np.maximum(w, 1e-3))[tuple(np.clip(np.round(q[:, ::-1]).astype(int), 0, np.array(D.shape) - 1).T)]
near, far = np.percentile(D[A > .9], [99.8, .2])
if D[A > .9].mean() < (near + far) / 2 - .2 * (near - far):
    near, far = far, near
deep = 8 + G.deepest * np.clip((near - z) / (near - far), 0, 1)
points = np.c_[(q[:, 0] - V.shape[1] / 2) * mm, (V.shape[0] / 2 - q[:, 1]) * mm, deep]
lines = grooves(points)

arcs, radius, centre = [], [], []
for g in lines:                                                                # the circle through each groove, to a whole millimetre
    a = np.linalg.lstsq(np.c_[2 * g, np.ones(len(g))], (g ** 2).sum(1), rcond=None)[0]
    r = round(float(np.sqrt(a[2] + a[0] ** 2 + a[1] ** 2)))
    m = g[len(g) // 2]
    c = np.array([a[0], m[1] - np.sqrt(max(r * r - (m[0] - a[0]) ** 2, 0))])
    ends = [np.arctan2(*(p - c)[::-1]) for p in (g[0], g[-1])]
    t = np.linspace(*ends, 73)
    arcs.append(np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)])
    radius.append(r)
    centre.append(c)
arcs, centre, sizes = np.array(arcs), np.array(centre), sorted(set(radius))
found, both = seen(arcs)
wrong = np.median(np.abs(-found[both, 2] - deep[both]))
slip, ok = seen(arcs + np.random.default_rng(0).normal(0, .3, (len(arcs), 1, 2)))
letter = {r: (chr(65 + i) if i < 26 else chr(65 + i - 26) * 2) for i, r in enumerate(sizes)}

X, Y = (lambda v: v + 105), (lambda v: 142 - v)
text = [f'<path fill="none" stroke="#000" stroke-width=".12" d="M' + ' '.join(f'{X(a):.2f},{Y(b):.2f}' for a, b in g[::4]) + '"/>' for g in arcs]
text += [f'<circle cx="{X(c[0]):.2f}" cy="{Y(c[1]):.2f}" r=".28" fill="#c00"/><text x="{X(c[0]) + .5:.2f}" y="{Y(c[1]) + .4:.2f}" '
         f'font-size="1.5" fill="#c00">{letter[r]}</text>' for c, r in zip(centre, radius)]
say = lambda y, size, words: text.append(f'<text x="12" y="{y}" font-size="{size}">{words}</text>')
say(13, 4, f'An animal in {len(arcs)} scratches')
say(18.5, 2.6, 'Print at 100 %, tape it on black acrylic, prick each red centre through it. Take the paper off. Set the compass, scratch each arc lightly.')
say(22.5, 2.6, 'Then one small lamp, 45 degrees above, all other lights out, the eyes at 60 cm; sway. Computed: nobody has made it.')
rows = [sizes[i:i + 12] for i in range(0, len(sizes), 12)]
for i, some in enumerate(rows):
    say(280 + 3.4 * i, 2.5, ('Compass, mm: ' if not i else '') + '  '.join(f'{letter[r]} {r}' for r in some))
y = 283.5 + 3.4 * (len(rows) - 1)
text.append(f'<path d="M12 {y}h50M12 {y - 1}v2M62 {y - 1}v2" stroke="#000" stroke-width=".2"/>'
            f'<text x="64" y="{y + 1}" font-size="2.6">50 mm: check this with a ruler</text>')
kit.new(G, 'compass-a4.svg').write_text('<svg xmlns="http://www.w3.org/2000/svg" width="210mm" height="297mm" viewBox="0 0 210 297" font-family="'
                                        'Arial, sans-serif"><rect width="210" height="297" fill="#fff"/>' + '\n'.join(text) + '</svg>\n', 'utf-8')
s = 7.
page = np.full((int(297 * s), int(210 * s), 3), 250, np.uint8)
page = kit.lines(page, [(np.c_[X(g[:, 0]), Y(g[:, 1])] * s, (30, 30, 30), 1) for g in arcs])
for c in centre:
    cv2.circle(page, (int(X(c[0]) * s), int(Y(c[1]) * s)), 3, (200, 0, 0), -1, cv2.LINE_AA)
page = kit.words(page, [(84, 95, f'An animal in {len(arcs)} scratches', 30, (20, 20, 20), 'ls'),
                        (84, 135, 'red: prick the centres. black: scratch the arcs. the page itself is compass-a4.svg', 20, (90, 90, 90), 'ls')])
file = kit.save(G, 'compass-a4.jpg', page)
kit.done(G, 'computed from the captured outline and depth; nobody has made it; the depth is set by eye', 'compass-a4.svg', file,
         arcs=len(arcs), compass_settings=len(sizes), test_depth_wrong_by_mm=float(wrong), seen_by_both_eyes=float(both.mean()),
         a_slip_of_0_3_mm_wrong_by_mm=float(np.median(np.abs(-slip[ok, 2] - deep[ok]))))
