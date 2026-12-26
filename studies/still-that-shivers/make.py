"""Merges that are all as likely as the photograph. The noise of the sensor, of the one noise model that the merge itself was given,
is drawn anew on every plane and carried through the merge of this very window in numpy; what the merge chose stays chosen.
`off` says how far that merge in numpy is from the engine's own, which the window keeps."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, draws=6, x=0, y=0, side=260, zoom=4)
W = kit.Planes(G.planes, G.turn, G.master, least=8)
import bench.replay as _                                                                # noqa: E402,F401
from bench import NotTold, Window                                                               # noqa: E402

R = sys.modules['bench.replay']
R.THREADS = 2
need = R.Merge.gb(len(W), W.w.about['rect'][2] * W.w.about['rect'][3], W.w.about['planes'])
if need > 5:
    kit.lacks(f'it needs a smaller window: this one takes about {need:.0f} GB to merge in numpy, and 5 is the most')
try:
    m = R.Merge(W.w, W.w.recipe)
except NotTold as why:
    kit.lacks(f'the merge in numpy does not know this one: {why}')
w = Window(G.planes, turn=G.turn)                                                # the place that was asked for: round it the merge lacks its neighbours
a, b = (int(p - q) for p, q in zip(w.where(0, 0)[::-1], m.w.where(0, 0)[::-1]))
shown = lambda sites: m.shown(m.w, sites)[a:a + w.shape[0], b:b + w.shape[1]]
still = shown(np.clip(m.total(m.levels), m.low, m.high))
off = float(np.percentile(np.abs(still - w.whole), 99))
if off > .5:
    kit.lacks(f'the merge in numpy is {off:.1f} sensor steps from the engine\'s own at this window, so nothing of it is believed')
told = {}


def noise(q, seed):
    """Fresh noise for the sites of plane q: its variance as the window holds it, for one green twice that of the mean of two."""
    data = m.w._read(q)
    if q not in told:
        light, var = np.maximum(.5 * (data[1] + data[2]), 0)[::5, ::5].ravel(), data[-1][::5, ::5].ravel()
        o, n = light.argsort(), max(light.size // 5, 1)
        (dim, a), (lit, b) = ([np.median(v[part]) for v in (light, var)] for part in (o[:n], o[-n:]))
        slope = max((b - a) / max(lit - dim, 1e-6), 0)
        told[q] = max(2 * (a - slope * dim), 0), 2 * slope
    dark, slope = told[q]
    sites = data[:-1]
    made = np.random.default_rng([seed, q]).standard_normal(sites.shape, np.float32)
    return made * np.sqrt(dark + slope * np.maximum(sites, 0)).astype(np.float32)


moves = np.stack([shown(m.total(m.merged(planes=lambda q, s=s: noise(q, s)))).astype(np.float32) for s in range(G.draws)])
error = np.sqrt((moves[..., 1] ** 2).mean(0))
error = np.sqrt(kit.soft(error ** 2, 3))
lv = np.maximum(kit.soft(still[..., 1], 1), 1)
share = 100 * error / lv
n = min(G.side, *w.shape)
H, V = w.shape
if G.x or G.y:
    x0, y0 = w.where(0, 0)
    i, j = int(np.clip(G.y - y0 - n / 2, 0, H - n)), int(np.clip(G.x - x0 - n / 2, 0, V - n))
else:                                                                          # dark skin beside something bright: where it trembles
    score = cv2.blur(np.minimum(share, 30), (n, n)) * np.sqrt(cv2.blur((lv > 60).astype(np.float32), (n, n)) + .05)
    r = min(H, V) // 5
    cut = score[n // 2 + r:H - n // 2 - r, n // 2 + r:V - n // 2 - r]
    i, j = np.array(np.unravel_index(cut.argmax(), cut.shape)) + r if cut.size else ((H - n) // 2, (V - n) // 2)
at = np.s_[i:i + n, j:j + n]
camera = W.camera
gain = kit.exposure(W.seen(still[at]), 98.5, 2.4)
z = G.zoom


def frame(k):
    v = kit.toned(W.seen(still[at] + (moves[(slice(k, k + 1), *at)][0] if k >= 0 else 0)), gain)
    im = np.zeros((n * z + 60, n * z, 3), np.uint8)
    im[:n * z] = cv2.resize(kit.u8(v), None, fx=z, fy=z, interpolation=cv2.INTER_NEAREST)
    return kit.words(im, [(10, n * z + 38, f'{G.draws} merges, each as likely as the photograph. the noise is computed', 22, kit.DIM, 'ls')])


name = kit.film(G, 'still-that-shivers', (frame((t // 3) % G.draws) for t in range(144)), fps=24)
top = max(3., float(np.round(np.percentile(share, 97))))
t = np.clip(share / top, 0, 1)[..., None]
heat = np.clip(t * 2, 0, 1) * np.array([.93, .60, .16]) * (1 - np.clip(t * 2 - 1, 0, 1)) + np.clip(t * 2 - 1, 0, 1) * np.array([1, .95, .85])
pair = kit.strip([kit.u8(kit.toned(W.seen(still), kit.exposure(W.seen(still), 98.5, 2.4))), kit.u8(heat.astype(np.float32))], 16)
pair = kit.fit(pair, w=2000)
page = np.zeros((pair.shape[0] + 110, 2000, 3), np.uint8)
page[:pair.shape[0]] = pair
page = kit.words(page, [(20, pair.shape[0] + 42, 'the merge', 28, kit.INK, 'ls'),
                        (1016, pair.shape[0] + 42, f'how far noise alone would move each pixel: black 0, white {top:.0f} % of it', 26, kit.AMBER, 'ls'),
                        (20, pair.shape[0] + 84, f'the middle pixel {np.median(share):.1f} %, one in ten over {np.percentile(share, 90):.1f} %. '
                         'computed from the noise model of the merge', 24, kit.DIM, 'ls')])
files = [name, kit.save(G, 'error-bars.jpg', page)]
x0, y0 = w.where(int(i), int(j))
kit.done(G, 'captured light with computed noise: no frame of the film was captured', *files, draws=G.draws, planes=len(W),
         off_the_engine_in_sensor_steps=off, middle_error_in_percent=float(np.median(share)), corner=[int(x0), int(y0)])
