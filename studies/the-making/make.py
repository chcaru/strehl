"""The making of a picture as panes of glass. The first version stands whole at the back; every later pane holds the light of its
version only where that step changed something, and says how much of the animal it touched. `put_together` tests it: all panes
laid on each other give the last version."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, least=1.2, names='', turned=56., tilt=9., apart=.36)
if not 2 <= len(G.versions) <= 12:
    kit.lacks(f'it needs two versions at least, and twelve at the most: these are {len(G.versions)}')
steps = [kit.picture(f, G.turn, px=1500) for f in G.versions]
if len({(s.size, s.light.shape) for s in steps}) > 1:
    kit.lacks('it needs versions in one frame: these have different sizes, so nobody can say what a step changed')
shown = [kit.encode(np.clip(s.light, 0, 1)) for s in steps]
A = kit.animal(steps[-1], G.outline)
y0, y1, x0, x1 = kit.box(A, .02)
shown, A = [s[y0:y1, x0:x1] for s in shown], A[y0:y1, x0:x1]
names = [n.strip() for n in G.names.split(',')] if G.names else [pathlib.Path(f).stem.replace('-', ' ').replace('_', ' ') for f in G.versions]
if len(names) != len(steps):
    kit.lacks(f'it needs a name for each version: {len(steps)} versions, {len(names)} names')
panes, touched = [np.dstack([shown[0] * A[..., None], A]).astype(np.float32)], []
sofar = shown[0]
for before, s in zip(shown, shown[1:]):
    a = kit.soft(kit.ramp(np.abs(s - before).max(-1) * 255, G.least, 4 * G.least), .8)
    sofar = sofar * (1 - a[..., None]) + s * a[..., None]
    touched.append(float(100 * (a[A > .5] > .5).mean()))
    a = a * A
    panes.append(np.dstack([s * a[..., None], a]).astype(np.float32))
off = float(np.abs(sofar - shown[-1])[A > .5].mean() * 255)
H, W0 = A.shape
a, b, far, w = np.radians(G.turned), np.radians(G.tilt), 5., W0 / H
scale, middle = 1., (0., 0.)


def corners(i):
    """The four corners of pane i on the page: the last one stands in front."""
    z, out = (len(panes) - 1 - i) * G.apart, []
    for x, y in ((-w / 2, -.5), (w / 2, -.5), (w / 2, .5), (-w / 2, .5)):
        X, Z = x * np.cos(a) - z * np.sin(a), x * np.sin(a) + z * np.cos(a)
        Y, Z = y * np.cos(b) - Z * np.sin(b), y * np.sin(b) + Z * np.cos(b)
        out.append([X * far / (far + Z) * scale + middle[0], Y * far / (far + Z) * scale + middle[1]])
    return np.float32(out)


ends = np.concatenate([corners(i) for i in range(len(panes))])
PW = 2600
scale = min((PW - 160) / np.ptp(ends[:, 0]), 1700 / np.ptp(ends[:, 1]))
middle = PW / 2 - (ends[:, 0].min() + ends[:, 0].max()) / 2 * scale, 60 - ends[:, 1].min() * scale
PH = int(np.ptp(ends[:, 1]) * scale) + 230
page, text = np.zeros((PH, PW, 3), np.float32), []
for i, v in enumerate(panes):                                                   # from the back to the front
    c = corners(i)
    M = cv2.getPerspectiveTransform(np.float32([(0, 0), (W0, 0), (W0, H), (0, H)]), c)
    v = cv2.warpPerspective(v, M, (PW, PH), flags=cv2.INTER_AREA)
    glass = cv2.warpPerspective(np.ones((H, W0), np.float32), M, (PW, PH))[..., None]
    page = page * (1 - v[..., 3:] * .97) * (1 - .10 * glass) + v[..., :3] + .012 * glass
    page = kit.lines((np.clip(page, 0, 1) * 255 + .5).astype(np.uint8), [([*map(tuple, c), tuple(c[0])], kit.HAIR, 1)]).astype(np.float32) / 255
    share = 'whole' if i == 0 else f'{touched[i - 1]:.{0 if touched[i - 1] >= 1 else 1}f} % of it'
    text += [(c[3][0] + 4, c[3][1] + 40, names[i], 28, kit.INK, 'ls'), (c[3][0] + 4, c[3][1] + 70, share, 21, kit.DIM, 'ls')]
text.append((80, PH - 26, 'each pane holds only what that step changed. the gaps are drawn', 25, kit.DIM, 'ls'))
file = kit.save(G, 'the-making.jpg', kit.words((page * 255 + .5).astype(np.uint8), text))
kit.done(G, 'light from the versions themselves; moved, each onto a pane of its own', file, versions=len(panes),
         percent_changed_by_each_step=[round(t, 2) for t in touched], put_together_off_by_steps_of_255=off)
