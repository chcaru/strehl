"""A print with silver under its glints. The plate says where the foil lies; the film turns the sheet under a lamp, and each glint
fires at a tilt of its own. Which tilt is dealt out by chance and marked so: one picture does not hold it."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402
from scipy import ndimage                                                               # noqa: E402

G = kit.given(__file__, share=.05, film=True)
P = kit.picture(G.master, G.turn, px=2700)
A = kit.animal(P, G.outline)
y0, y1, x0, x1 = kit.box(A)
V, A = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1]
L = kit.level(V)
over = (kit.soft(L, .8) - kit.soft(L, 14)) * (A > .7)                          # a glint: brighter than the skin round it
least = max(float(np.quantile(over[A > .7], 1 - G.share)), .02)
foil = np.clip((over - least) / least + .5, 0, 1)
lab, n = ndimage.label(foil > .5)
if n < 60:
    kit.lacks(f'it needs an animal that glitters: only {n} glints stand out of its skin')
keep = 1 - cv2.dilate((foil > .3).astype(np.float32), np.ones((3, 3), np.uint8))
rest = V * keep[..., None]                                                      # under the foil the ink is that of the skin beside it
for r in (3, 9, 27):
    share = kit.soft(keep, r)
    beside = np.stack([kit.soft(rest[..., c], r) for c in range(3)], -1) / np.maximum(share, 1e-4)[..., None]
    fill = np.clip(share * 8, 0, 1) * (1 - keep)
    rest, keep = rest + beside * fill[..., None], keep + fill
rest = rest * .8
rng = np.random.default_rng(7)
own = np.r_[0, rng.normal(0, 11, n)]                                           # degrees of tilt at which each glint fires
across = np.r_[0, rng.normal(0, 14, n)]
tint = V / np.maximum(V.max(-1, keepdims=True), 1e-4)
tint = tint * .75 + .25


def sheet(a, b, w=1080):
    fire = np.exp(-(((own - a) / 3.6) ** 2 + ((across - b) / 9) ** 2))[lab]
    v = rest + kit.soft(foil * fire, .7)[..., None] * tint * 2.6 + foil[..., None] * tint * .03
    v = kit.fit(v, w=w)
    v = v + np.dstack([kit.soft(v[..., c] * (v[..., c] > .8), w / 190) for c in range(3)]) * .35
    q = kit.u8(np.clip(v, 0, 1))
    h = q.shape[0]
    s = w * .09 * np.sin(np.radians(a * 2.2))                                   # the sheet itself turns
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (w, 0), (w, h), (0, h)]),
                                    np.float32([(30 + max(s, 0), 30 + max(s, 0)), (w - 30 + min(s, 0), 30 - min(s, 0)),
                                                (w - 30 + min(s, 0), h - 30 + min(s, 0)), (30 + max(s, 0), h - 30 - max(s, 0))]))
    out = np.zeros((h + 60, w, 3), np.uint8)
    out[:h] = cv2.warpPerspective(q, M, (w, h), flags=cv2.INTER_AREA)
    return kit.words(out, [(30, h + 34, f'tilted by {a:+.0f} degrees. simulated: no print was made', 24, kit.DIM, 'ls')])


files = [kit.save(G, 'tilts.jpg', kit.strip([sheet(a, 0, 780) for a in (-10, 0, 10)], 12)),
         kit.save(G, 'plate-silver.png', (255 * (1 - foil)).astype(np.uint8)), kit.save(G, 'plate-ink.jpg', kit.u8(np.clip(rest, 0, 1)))]
if G.film:
    files.append(kit.film(G, 'turned', (sheet(15 * np.sin(t / 150 * 2 * np.pi), 9 * np.sin(t / 150 * 4 * np.pi)) for t in range(150))))
kit.done(G, 'where the glints lie is captured; how they fire is dealt out by chance and simulated', *files, glints=n,
         silver_covers_percent_of_the_animal=float(100 * (foil > .5).sum() / (A > .5).sum()))
