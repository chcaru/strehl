"""The dial that a polariser is, turned after the capture. Under a plain pass and a crossed pass, light = matte + mirror; a polariser
turned by an angle lets through all the matte and cos^2 of the mirror. Every frame is that sum of two captures."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, film=True)
P = kit.picture(G.master, G.turn, px=3000)
A = kit.animal(P, G.outline)
matte, mirror, told = kit.second(P, A, G.master, G.crossed, G.turn)
y0, y1, x0, x1 = kit.box(A)
matte, mirror = (v[y0:y1, x0:x1] * A[y0:y1, x0:x1, None] for v in (matte, mirror))
inside = A[y0:y1, x0:x1] > .9
plain = kit.exposure((matte + mirror)[inside], 97, 1.6)
deep = kit.exposure(matte[inside], 97, 1.3)
views = [kit.toned(v, g) for v, g in ((mirror, plain), (matte + mirror, plain), (matte, deep))]
w = 900
row = kit.strip([kit.fit(kit.u8(v), w=w) for v in views], 24)
h = row.shape[0]
page = np.zeros((h + 170, row.shape[1], 3), np.uint8)
page[:h] = row
text = []
for i, (a, b) in enumerate((('mirror light alone', 'what the crossed pass cannot see. computed'), ('as captured', 'both lights at once'),
                            ('matte light alone', f'the crossed pass, lifted by {np.log2(deep / plain):.1f} stops'))):
    x = i * (w + 24) + 16
    text += [(x, h + 60, a, 40, kit.INK, 'ls'), (x, h + 108, b, 28, kit.DIM, 'ls')]
files = [kit.save(G, 'two-lights.jpg', kit.words(page, text))]
if G.film:
    s = 1080 / max(matte.shape[0], matte.shape[1])
    small = [cv2.resize(v, None, fx=s, fy=s, interpolation=cv2.INTER_AREA) for v in (matte, mirror)]

    def turned():
        for t in range(240):
            d = 45 - 45 * np.cos(2 * np.pi * t / 240)                          # 0: along the light, 90: across it
            c = np.cos(np.radians(d)) ** 2
            v = kit.u8(kit.toned(small[0] + c * small[1], plain * (deep / plain) ** (1 - c)))
            im = np.zeros((v.shape[0] + 90, v.shape[1], 3), np.uint8)
            im[:v.shape[0]] = v
            m = np.array([70, v.shape[0] + 46])
            ring = [m + 30 * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 49)]
            u = 30 * np.array([np.cos(np.radians(d)), -np.sin(np.radians(d))])
            yield kit.words(kit.lines(im, [(ring, kit.HAIR, 1), ([m - u, m + u], kit.INK, 2)]),
                            [(120, m[1] + 9, f'the polariser at {d:.0f} degrees. computed from two captures', 24, kit.DIM, 'ls')])
    files.append(kit.film(G, 'dial', turned()))
share = float(np.median((mirror.sum(-1) / np.maximum((matte + mirror).sum(-1), 1e-6))[inside]))
kit.done(G, 'computed from two captures; how dark the crossed pass is on matte skin is a guess from this animal', *files,
         mirror_share_of_the_light=share, **told)
