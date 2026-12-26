"""The stack as lines. Wherever the plane of focus is a whole number there is a line; its width carries the light of the place, and
the photograph shows inside it. Seen small, the lines are the photograph again: `likeness` says how nearly."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, high=4400, lines_at_most=140, tilt=50., turned=50., lift=1.0, lens_at='last')
P = kit.picture(G.master, G.turn, px=G.high)
A = kit.animal(P, G.outline)
d, c = kit.depth(G.depth, G.turn, P)
y0, y1, x0, x1 = kit.box(A)
D = kit.nearer(kit.height(d, c, A, A.shape, rough=2.2), G.lens_at)[y0:y1, x0:x1]
V, A = P.light[y0:y1, x0:x1], A[y0:y1, x0:x1]
D = kit.soft(D, 3)
low, high = np.percentile(D[A > .8], [.5, 99.5])
every = max(1, int(np.ceil((high - low) / G.lines_at_most)))                   # a deep stack: every second plane, or third
D = D / every
gy, gx = np.gradient(D)
slope = np.maximum(kit.soft(np.hypot(gx, gy), 2), 1 / 90)                      # planes a pixel
n = kit.soft(V.max(2), 4) / np.maximum(kit.soft(A, 4), .2)
share = np.clip(np.maximum(.95 * np.sqrt(n), n), .10, .74)                     # of the space between two lines, what a line may fill
half = np.clip(share / 2 / slope, .55, 11)
line = np.clip(half - np.abs(D - np.round(D)) / slope + .5, 0, 1)
E = np.minimum(V / share[..., None], 1) * (line * A)[..., None]

small = lambda a: cv2.resize(a, (a.shape[1] // 32, a.shape[0] // 32), interpolation=cv2.INTER_AREA)
inside = small(A) > .97
likeness = float(np.corrcoef(small(E)[inside].ravel(), small(V)[inside].ravel())[0, 1])
light = float(np.median(small(E)[inside].sum(1) / np.maximum(small(V)[inside].sum(1), 1e-4)))
ks = range(int(np.floor(low / every)), int(np.ceil(high / every)) + 1)
drawn = sum(bool((line * A * (np.round(D) == k)).max() > .5) for k in ks)


def page(image, first, second):
    w = max(1500, image.shape[1])
    image = kit.fit(image, w=w)
    out = np.zeros((image.shape[0] + 150, w, 3), np.uint8)
    out[:image.shape[0]] = kit.u8(np.clip(image, 0, 1))
    return kit.words(out, [(48, image.shape[0] + 34, first, 32, kit.INK, 'ls'), (48, image.shape[0] + 82, second, 25, kit.DIM, 'ls')])


flat = kit.fit(E, h=2300) if E.shape[0] > 2300 else E
said = f'every line is one position of the focus: {drawn} lines, {every} plane{"s" * (every > 1)} apart'
files = [kit.save(G, 'lines.jpg', page(flat, said, 'computed lines, filled with the photograph. stand back and they are the photograph'))]

# The same lines, stood up at their height and seen from the side.
tl, az = np.radians(G.tilt), np.radians(G.turned)
zoom, W, H = 1700 / E.shape[0], 3000, 2600
M0 = np.array([[np.cos(az), -np.sin(az)], [np.sin(az) * np.cos(tl), np.cos(az) * np.cos(tl)]]) * zoom
rise = G.lift * .30 * E.shape[1] * zoom / len(ks) * np.sin(tl)
view = np.zeros((H, W, 3), np.float32)
K = np.round(D).astype(int)
for k in ks:
    body = (np.clip(D - k + .5, 0, 1) * (A > .4)).astype(np.float32)
    o = M0 @ np.array([-E.shape[1] / 2, -E.shape[0] / 2])
    M = np.c_[M0, [W / 2 + o[0], H / 2 + o[1] - (k - (ks[0] + ks[-1]) / 2) * rise]].astype(np.float32)
    put = lambda a: cv2.warpAffine(a, M, (W, H), flags=cv2.INTER_AREA)
    view = view * (1 - put(body)[..., None]) + put(np.where((K == k)[..., None], E, 0).astype(np.float32))
files.append(kit.save(G, 'lines-standing.jpg', page(kit.trim(view * 1.5), 'the same lines, each standing at its height',
                                                    'lines and view are computed. the height is set by eye: no scale was measured')))

# The middle of every line as one path, for a machine.
S, F, on = 300 / D.shape[0], D[::2, ::2], cv2.erode((A[::2, ::2] > .4).astype(np.uint8), np.ones((3, 3), np.uint8)) > 0
fy, fx = np.gradient(F)
paths, metres = [], 0.
for k in ks:
    d_ = ''
    for q in cv2.findContours((F >= k).astype(np.uint8), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0]:
        x, y = q[:, 0].T
        a, b = fx[y, x], fy[y, x]
        t = np.clip((k - F[y, x]) / np.maximum(a * a + b * b, 1e-6), -2 / np.maximum(np.hypot(a, b), 1e-3), 2 / np.maximum(np.hypot(a, b), 1e-3))
        fine, keep = np.c_[x + t * a, y + t * b].astype(np.float32), on[y, x]             # from the pixel's edge onto the line itself
        for some, ok in zip(np.split(fine, np.flatnonzero(np.diff(keep)) + 1), np.split(keep, np.flatnonzero(np.diff(keep)) + 1)):
            long = np.hypot(*np.diff(some, axis=0).T).sum() * 2 * S
            if ok[0] and long > 2.5:
                metres += long / 1000
                d_ += 'M' + 'L'.join(f'{u * 2 * S:.2f} {v * 2 * S:.2f}' for u, v in cv2.approxPolyDP(some[:, None], .15, False)[:, 0])
    paths += [f'<path id="plane-{abs(k * every)}" d="{d_}"/>'] * bool(d_)
w = D.shape[1] * S
kit.new(G, 'lines.svg').write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" width="{w:.0f}mm" height="300mm" viewBox="0 0 {w:.0f} 300"><rect width="{w:.0f}" '
    'height="300" fill="#000"/><g fill="none" stroke="#fff" stroke-width=".1">' + '\n'.join(paths) + '</g></svg>', 'utf-8')
kit.done(G, 'computed lines, light from the photograph; the standing view is moved, and its height is set by eye', *files, 'lines.svg',
         lines=drawn, planes_between_lines=every, likeness_seen_small=likeness, light_seen_small=light, metres_of_line=round(metres, 1))
