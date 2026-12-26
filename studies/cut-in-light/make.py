"""A sheet of grooves that shows the animal at its captured depth. `test` reads the finished lines back with two eyes and says
how deep the points stand; `control` is the same with the depths dealt out by chance, and must fail."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402
from grooves import LAMP, SWING, eye, glints, grooves, seen                             # noqa: E402

G = kit.given(__file__, points=9000, sheet_high=270., deepest=36., film=True)
P = kit.picture(G.master, G.turn, px=2400)
A = kit.animal(P, G.outline)
D = kit.height(*kit.depth(G.depth, G.turn, P), A, A.shape)
y0, y1, x0, x1 = kit.box(A, 0)
V, A, D = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1], D[y0:y1, x0:x1]
mm = (G.sheet_high - 40) / V.shape[0]                                          # a pixel on the sheet
sheet = (V.shape[1] * mm + 40, G.sheet_high)

# Where the glints stand: close where the animal is bright, and on its small lights first.
L = kit.encode(kit.level(V))
fine = np.clip((L - kit.soft(L, 5)) * 1.6, -.2, .5)
want = np.clip((kit.soft(L, 1.6) - .06) * 1.15 + fine, .03, 1) * (A > .6)
rng = np.random.default_rng(3)
apart = lambda f: (f * (.66 + 3.4 * (1 - want) ** 2.2) / mm)


def scatter(f):
    """Points that keep the distance the light asks for, the brightest placed first."""
    r, order = apart(f), np.argsort(-(want + fine + rng.normal(0, .04, want.shape)), axis=None)
    edge = int(r.max()) + 2
    taken, out = np.zeros((want.shape[0] + 2 * edge, want.shape[1] + 2 * edge), np.uint8), []
    for y, x in zip(*np.unravel_index(order, want.shape)):
        if want[y, x] < .04:
            break
        if not taken[y + edge, x + edge]:
            out.append((y, x))
            cv2.circle(taken, (int(x) + edge, int(y) + edge), int(r[y, x]), 1, -1)
    return np.array(out)


f = 1.
q = scatter(f)
for _ in range(4):                                                             # until about as many as were asked for
    if .85 < len(q) / G.points < 1.15:
        break
    f *= (len(q) / G.points) ** .55
    q = scatter(f)
if len(q) < 300:
    kit.lacks('too little of the animal is bright enough to be drawn with glints')
near, far = np.percentile(D[A > .9], [99.8, .2])
if D[A > .9].mean() < np.median(D[A > .5]) - .3 * (near - far):
    near, far = far, near
deep = 6 + G.deepest * np.clip((near - D[q[:, 0], q[:, 1]]) / (near - far), 0, 1)
points = np.c_[(q[:, 1] - V.shape[1] / 2) * mm, (V.shape[0] / 2 - q[:, 0]) * mm, deep]
strong = np.array([.3, .6, 1.])[np.digitize(want[q[:, 0], q[:, 1]], [.28, .6])]
lines = grooves(points)
found, both = seen(lines)
wrong = np.abs(-found[both, 2] - deep[both])
dealt = points.copy()
dealt[:, 2] = deep[rng.permutation(len(deep))]
bad, ok = seen(grooves(dealt))

w, h = sheet
kit.new(G, 'grooves.svg').write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.1f}mm" height="{h:.1f}mm" viewBox="0 0 {w:.1f} {h:.1f}"><title>Grooves. Lamp 45 '
    f'degrees above, 1.2 m off; eye at 60 cm</title><rect width="{w:.1f}" height="{h:.1f}" fill="#000"/><g fill="none" stroke="#cfd6dd">'
    + ''.join(f'<g id="pressure-{v}" stroke-width="{t}">' + '\n'.join('<path d="M' + ' '.join(
        f'{w / 2 + x:.3f},{h / 2 - y:.3f}' for x, y in g) + '"/>' for g in lines[strong == v]) + '</g>\n'
        for v, t in ((.3, .03), (.6, .06), (1., .1))) + '</g></svg>\n', 'utf-8')

film_colour = V / np.maximum(kit.soft(V.max(2), 2), .02)[..., None]


def view(a, high=1500, colour=0., cuts=.02):
    """The sheet as an eye sees it from the angle `a`: a glint on each groove, the bare cuts, the sheet's edge."""
    E, k = eye(a), high / (h * 1.12)
    wide = int(w * 1.12 * k)
    fwd = -E / np.linalg.norm(E)
    right = np.cross(fwd, [0, 1, 0])
    right /= np.linalg.norm(right)

    def on(xy):
        v = np.c_[xy, 0 * xy[:, :1]] - E
        z = v @ fwd
        return np.c_[wide / 2 + k * 600 * (v @ right) / z, high / 2 - k * 600 * v[:, 1] / z]
    g, ok = glints(lines, E)
    im, p = np.zeros((high * 2, wide * 2, 3), np.float32), on(g) * 2
    x, y = (np.clip(np.round(v / mm + s / 2), 0, s - 1).astype(int) for v, s in ((g[:, 0], V.shape[1]), (-g[:, 1], V.shape[0])))
    silver = np.array([.93, .97, 1.], np.float32)
    light = (silver * (1 - colour) + np.clip(film_colour[y, x], 0, 1.5) * colour) * strong[:, None]
    for (px, py), v in zip(p[ok], light[ok]):
        if 2 < px < wide * 2 - 2 and 2 < py < high * 2 - 2:
            cv2.circle(im, (int(px * 16), int(py * 16)), int(16 * .10 * k * 2), tuple(float(c) for c in v * 2.4), -1, cv2.LINE_AA, 4)
    im = cv2.resize(im, (wide, high), interpolation=cv2.INTER_AREA)
    im = im + kit.soft(im, .35 * k) * .5 + kit.soft(im, 1.6 * k) * .15
    out = (np.sqrt(np.clip(1 - np.exp(-1.6 * im), 0, 1)) * 255).astype(np.uint8)
    if cuts:
        bare = np.zeros(out.shape[:2], np.float32)
        for i in range(0, len(lines), 300):
            one = np.zeros(out.shape[:2], np.uint8)
            cv2.polylines(one, [np.round(on(g) * 16).astype(np.int32) for g in lines[i:i + 300, ::4]], False, 255, 1, cv2.LINE_AA, 4)
            bare += one / 255.
        out = np.maximum(out, (np.clip(bare * cuts, 0, .5)[..., None] * (205, 230, 255)).astype(np.uint8))
    rim = on(np.array([[-w / 2, -h / 2], [w / 2, -h / 2], [w / 2, h / 2], [-w / 2, h / 2], [-w / 2, -h / 2]]))
    return kit.lines(out, [(rim, (70, 72, 74), 1)])


def said(im, text):
    out = np.zeros((im.shape[0] + 62, im.shape[1], 3), np.uint8)
    out[:im.shape[0]] = im
    return kit.words(out, [(24, im.shape[0] + 40, text, 26, kit.DIM, 'ls')])


side = np.radians(13)
sheet_ = kit.strip([said(view(0, colour=1.), 'under a clear film with its colours, one lamp. computed'), np.vstack([
    said(view(a, 719, cuts=c), t) for a, c, t in ((-side, 0, 'the eye 13 degrees to the left'), (side, 0, 'and to the right'))])], 14)
files = [kit.save(G, 'cut-in-light.jpg', sheet_)]
E = lambda s: np.arctan2(s * 32., 600.)
files.append(kit.save(G, 'cut-in-light-crossed-eyes.jpg', kit.strip([view(E(1), 1200, 1., 0), view(E(-1), 1200, 1., 0)], 20)))
if G.film:
    files.append(kit.film(G, 'cut-in-light', (said(view(side * np.sin(2 * np.pi * i / 120), 1100, float(np.clip((i - 60) / 20, 0, 1))),
                                                   'the eye walks from side to side. computed: no sheet is cut') for i in range(120))))
kit.done(G, 'computed from the captured depth and light; no sheet was cut; the depth is set by eye, for no scale was measured', *files,
         'grooves.svg', grooves=len(lines), metres=round(float(np.hypot(*np.moveaxis(np.diff(lines, axis=1), 2, 0)).sum() / 1000), 1),
         test_depth_wrong_by_mm=float(np.median(wrong)), test_slope=float(np.polyfit(deep[both], -found[both, 2], 1)[0]),
         seen_by_both_eyes=float(both.mean()), control_slope=float(np.polyfit(deep[ok], -bad[ok, 2], 1)[0]))
