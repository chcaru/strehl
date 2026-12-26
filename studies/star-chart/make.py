"""The glints of an animal as a chart of stars. A star is a peak of light over what lies round it; its size is its brightness."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, stars=2600, body=0.)
P = kit.picture(G.master, G.turn, px=4800)
A = kit.animal(P, G.outline)
y0, y1, x0, x1 = kit.box(A)
V, A = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1]
L = kit.soft(kit.level(V), 1.6)
over = L - kit.soft(L, 9)
peak = (L == cv2.dilate(L, np.ones((13, 13), np.uint8))) & (over > .15 * L) & (A > .8) & (L > .004)
ys, xs = np.nonzero(peak)
if len(ys) < 60:
    kit.lacks(f'it needs an animal that glitters: only {len(ys)} glints stand out of its skin')
o = np.argsort(-L[ys, xs])[:G.stars]
ys, xs = ys[o], xs[o]
light = kit.soft(np.maximum(L - kit.soft(L, 14), 0), 4)[ys, xs]                  # how much light a glint gives, and not only how bright
o = np.argsort(-light)
ys, xs, light = ys[o], xs[o], np.maximum(light[o], light.max() / 1000)
mag = -2.5 * np.log10(light / light[0])                                        # as astronomers count: five steps are a hundredfold
colour = np.stack([kit.soft(V[..., c], 2)[ys, xs] for c in range(3)], -1)
colour = colour / colour.max(1, keepdims=True) * .75 + .25
W = 2000
a, b = np.percentile(np.c_[xs, ys], [.2, 99.8], axis=0)
f = min((W - 260) / (b[0] - a[0]), 2500 / (b[1] - a[1]))
H = int((b[1] - a[1]) * f) + 420
at = (np.c_[xs, ys] - (a + b) / 2) * f + (W / 2, H / 2 - 40)
im = np.zeros((H, W, 3), np.float32)
middle = np.array([W / 2, H / 2 - 40])
page = np.zeros((H, W, 3), np.uint8)
rings = [([middle + r * np.array([np.cos(a), np.sin(a)]) for a in np.linspace(0, 2 * np.pi, 181)], (44, 46, 52), 1)
         for r in np.arange(1, 6) * W / 11]
rings += [([middle + r * np.array([np.cos(a), np.sin(a)]) for r in (W / 11, 5 * W / 11)], (34, 36, 42), 1) for a in np.arange(12) * np.pi / 6]
page = kit.lines(page, rings)
span = float(np.clip(mag[int(.93 * len(mag))], 1.2, 6))                          # a chart fits its sizes to its faintest stars
size = lambda m: np.maximum(9 * 10 ** (-m / span), .8)
for (x, y), m, c in zip(at[::-1], mag[::-1], colour[::-1]):
    cv2.circle(im, (int(x * 16), int(y * 16)), int(size(m) * 16), tuple(float(v) for v in c), -1, cv2.LINE_AA, 4)
glow = kit.soft(im, 7) * .5
if G.body > 0:                                                                 # the photograph itself, faintly, under its stars
    M = np.float32([[f, 0, W / 2 - (a + b)[0] / 2 * f], [0, f, H / 2 - 40 - (a + b)[1] / 2 * f]])
    page = np.maximum(page, kit.u8(np.clip(cv2.warpAffine(V * A[..., None], M, (W, H), flags=cv2.INTER_AREA) * min(G.body, 1), 0, 1)))
page = np.maximum(page, kit.u8(np.clip(im + glow, 0, 1)))
steps = range(int(np.ceil(span)) + 1)
row = H - 120
for i, m in enumerate(steps):
    cv2.circle(page, ((90 + i * 66) * 16, row * 16), int(size(m) * 16), (230, 230, 226), -1, cv2.LINE_AA, 4)
page = kit.words(page, [(90 + i * 66, row + 44, str(m), 20, kit.DIM, 'ms') for i, m in enumerate(steps)] + [
    (90 + len(steps) * 66 + 10, row + 8, 'steps of brightness: five are a hundredfold', 22, kit.DIM, 'ls'),
    (80, 80, f'{len(xs):,} glints of one animal, as stars', 40, kit.INK, 'ls'),
    (W - 80, row + 8, 'light and place captured. ' + ('the body shines through' if G.body > 0 else 'the body is not drawn'), 22, kit.DIM, 'rs')])
file = kit.save(G, 'star-chart.jpg', page)
kit.new(G, 'star-chart.svg').write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}"><rect width="{W}" height="{H}" fill="#000"/>' + '\n'.join(
        f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{size(m):.2f}" fill="rgb({",".join(str(int(v)) for v in kit.encode(c) * 255)})"/>'
        for (x, y), m, c in zip(at, mag, colour)) + '</svg>\n', 'utf-8')
kit.done(G, 'places, colours and brightness captured; the stars are drawn', file, 'star-chart.svg', glints=len(xs),
         faintest=float(mag[-1]))
