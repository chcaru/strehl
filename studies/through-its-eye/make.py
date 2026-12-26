"""One animal seen through a compound eye. The angle between two facets says how many points the eye has for it at a distance; each
point holds the mean light of what the facet sees, a little more than its own hexagon."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, degrees=1.15, long_mm=40., acceptance=1.2)
P = kit.picture(G.master, G.turn, px=1800)
A = kit.animal(P, G.outline)
y0, y1, x0, x1 = kit.box(A, .08)
V = P.light[y0:y1, x0:x1] * A[y0:y1, x0:x1, None]
V = V * min(6., .8 / max(float(np.percentile(kit.level(V)[A[y0:y1, x0:x1] > .8], 96)), 1e-3))
h, w = V.shape[:2]
body = float(np.ptp(np.flatnonzero((A > .5).any(1)))) * .92


def eye(away_mm):
    """The animal at a distance in mm, in the hexagons of an eye of this sharpness."""
    n = np.degrees(2 * np.arctan(G.long_mm / 2 / away_mm)) / G.degrees          # facets along the animal
    d = body / n
    sees = kit.soft(np.clip(V, 0, 1.5), max(d * G.acceptance / 2.355, .5))
    i, j = np.mgrid[:int(h * 2 / d / 1.5) + 4, :int(w / d) + 3]
    x, y = (j + .5 * (i % 2)) * d, i * d * np.sqrt(3) / 2
    out = np.zeros((h * 2, w * 2, 3), np.uint8)
    angle = np.radians(np.arange(6) * 60 + 30)
    ring = np.c_[np.cos(angle), np.sin(angle)] * d / np.sqrt(3) * .95
    for a, b in zip(x.ravel(), y.ravel()):
        if a < w + d and b < h + d:
            c = kit.u8(np.clip(sees[min(int(b), h - 1), min(int(a), w - 1)], 0, 1))
            cv2.fillConvexPoly(out, np.int32(np.round((ring + (a, b)) * 2 * 16)), tuple(int(v) for v in c), cv2.LINE_AA, 4)
    return cv2.resize(out, (w, h), interpolation=cv2.INTER_AREA), n


H, views, text, x = 1000, [], [], 0
for away in (12.5 * G.long_mm, 5 * G.long_mm, 2 * G.long_mm):
    im, n = eye(away)
    views.append((kit.fit(im, h=H), f'{away / 10:.0f} cm away', f'{n:.0f} facets from end to end'))
views.append((kit.fit(kit.u8(np.clip(V, 0, 1)), h=H), 'the photograph', 'a person with a lens'))
page = kit.strip([v[0] for v in views], 20)
out = np.zeros((H + 200, page.shape[1], 3), np.uint8)
out[:H] = page
for im, a, b in views:
    text += [(x + 10, H + 46, a, 32, kit.INK, 'ls'), (x + 10, H + 84, b, 24, kit.DIM, 'ls')]
    x += im.shape[1] + 20
text.append((10, H + 158, f'an eye whose facets lie {G.degrees:g} degrees apart, and an animal of {G.long_mm:g} mm. computed: sharpness only, the colours are a person\'s', 26, kit.DIM, 'ls'))
file = kit.save(G, 'through-its-eye.jpg', kit.words(out, text))
kit.done(G, f'computed from the photograph; {G.degrees:g} degrees between facets and {G.long_mm:g} mm of length were given, not measured here', file)
