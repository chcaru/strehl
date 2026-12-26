"""The finished animal in slices by height, read from the stack's own depth map, each on a pane of glass, seen from the side."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, slices=7, turned=48., tilt=8., apart=.42, lens_at='last')
P = kit.picture(G.master, G.turn, px=2400)
A = kit.animal(P, G.outline)
D = kit.nearer(kit.height(*kit.depth(G.depth, G.turn, P), A, A.shape), G.lens_at)
y0, y1, x0, x1 = kit.box(A)
V, A, D = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1], D[y0:y1, x0:x1]
low, high = np.percentile(D[A > .5], [1, 99])
cuts = np.linspace(low, high, G.slices + 1)
cuts[0], cuts[-1] = -1e9, 1e9
h, w = 1., V.shape[1] / V.shape[0]
a, b, away = np.radians(G.turned), np.radians(G.tilt), 9.
place = lambda i: (i - (G.slices - 1) / 2) * G.apart * 1.15
W, scale, middle = 2600, 1., (0., 0.)


def seen(x, y, z):
    """A place of the row of panes (x to the right, y down, z towards the eye) on the page."""
    x, z = np.cos(a) * x + np.sin(a) * z, -np.sin(a) * x + np.cos(a) * z
    y, z = np.cos(b) * y + np.sin(b) * z, -np.sin(b) * y + np.cos(b) * z
    q = away / (away - z)
    return [x * q * scale + middle[0], y * q * scale + middle[1]]


ends = np.array([seen(x, y, place(i)) for i in range(G.slices) for x in (-w / 2, w / 2) for y in (-h / 2, h / 2)])
scale = (W - 120) / np.ptp(ends[:, 0])                                         # the row of panes fills the page
middle = 60 - ends[:, 0].min() * scale, 50 - ends[:, 1].min() * scale
H = int(np.ptp(ends[:, 1]) * scale) + 210

page, rows, shown = np.zeros((H, W, 3), np.float32), [], []
for i in range(G.slices):
    z = place(i)
    mask = np.clip((D - cuts[i]) / 1.5 + .5, 0, 1) * np.clip((cuts[i + 1] - D) / 1.5 + .5, 0, 1) * A
    corner = [seen(x, y, z) for x, y in ((-w / 2, -h / 2), (w / 2, -h / 2), (w / 2, h / 2), (-w / 2, h / 2))]
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (V.shape[1], 0), V.shape[1::-1], (0, V.shape[0])]), np.float32(corner))
    small = kit.soft(np.dstack([V * mask[..., None], mask]), .8)
    pane = cv2.warpPerspective(small, M, (W, H), flags=cv2.INTER_LINEAR)
    glass = np.zeros((H, W), np.float32)
    cv2.fillConvexPoly(glass, np.int32(np.round(corner)), 1., cv2.LINE_AA)
    page = page * (1 - .10 * glass[..., None]) + .0035 * glass[..., None]
    page = page * (1 - pane[..., 3:]) + pane[..., :3]
    rows.append((corner + corner[:1], kit.HAIR, 1))
    x, y = corner[3]
    shown += [(x + 8, y + 44, str(i + 1), 30, kit.INK, 'ls'),
              (x + 8, y + 74, f'planes {abs(max(cuts[i], low)):.0f} to {abs(min(cuts[i + 1], high)):.0f}', 19, kit.DIM, 'ls')]
    rows.append(([(x, y), (x, y + 46)], kit.HAIR, 1))
page = kit.lines(kit.u8(np.clip(page, 0, 1)), rows)
page = kit.words(page, shown + [(30, H - 22, 'one photograph, parted by the plane in which each place was sharp. the gaps are drawn, not measured',
                                 22, kit.DIM, 'ls')])
file = kit.save(G, 'slices.jpg', page)
kit.done(G, 'light from the photograph; moved, each slice onto a pane of its own; the gaps are drawn', file, slices=G.slices,
         planes_from=float(abs(low)), planes_to=float(abs(high)))
