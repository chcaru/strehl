"""Two eyes inside one lens. A wide lens sees from many places at once; a stack holds enough of that to part them again. The surface is
the merge, moved by its plane of focus; the light of each glint is what crossed the lens on that side, read in the planes out of
focus. The skin moves by `apart_px` at most between the eyes, and the glints change as they did in the lens."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, x=0, y=0, side=760, eye=.6, stronger=2., lens_at='last')
W = kit.Planes(G.planes, G.turn, G.master, least=40)
B, (i0, j0) = kit.block(W, G.side, (G.x, G.y))
if G.lens_at != 'last':
    B = B[::-1]
K, H, V, _ = B.shape
r = kit.disc(B)                                                                # how far a glint spreads, in pixels for a plane
z, c = kit.focus(B)
D = kit.dense(z, c)
# a glint lies at the depth of what it mirrors and not of the skin: only what most of a neighbourhood says is the surface
D = kit.soft(cv2.medianBlur(np.clip(D * 255 / K, 0, 255).astype(np.uint8), 2 * (G.side // 44) + 1).astype(np.float32) * K / 255, 3)
still = np.maximum(W.whole[i0:i0 + H, j0:j0 + V], 0)
tone = kit.exposure(still, 98, 2.)
bright = kit.ramp(kit.soft(still.max(-1), .8) * tone, .12, .52)[..., None]
I, J = np.mgrid[:H, :V].astype(np.float32)
us = np.array([-.8, -.6, -.4, -.2, 0, .2, .4, .6, .8], np.float32)


def through():
    """The light of each pixel that crossed the lens at each of `us`, over its mean across the lens."""
    out, n = np.zeros((len(us), H, V), np.float32), np.zeros((H, V), np.float32)
    for k in range(K):
        d = k - D
        w = ((np.abs(d) >= 5) & (np.abs(d) <= 16)) * d * d                     # the light of a disc thins as it grows: weighed back
        if not w.any():
            continue
        p = kit.soft(B[k].astype(np.float32).mean(-1), .8)
        n += w
        for o, u in enumerate(us):
            out[o] += w * cv2.remap(p, J + r * u * d, I, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    out = np.stack([kit.soft(v / np.maximum(n, 1), .7) for v in out]) + 4
    return np.clip(np.log2(out / out.mean(0)), -2.5, 2.5)


sides = through()
front = float(np.percentile(D, 98))
m = int(np.clip(.8 * r * G.stronger * (front - np.percentile(D, 1)) + 2, .02 * V, .16 * V))      # what lies past the rim was not kept: cut off


def view(u, glints=True, amount=1.):
    v = still
    if glints:
        t = np.clip((u - us[0]) / (us[1] - us[0]), 0, len(us) - 1.001)
        v = v * 2 ** ((sides[int(t)] * (1 - t % 1) + sides[int(t) + 1] * (t % 1))[..., None] * bright)
    a = float(r * u * G.stronger * amount)
    d = D.copy()
    for _ in range(10):                                                        # the depth met at each place of the view
        d = .5 * d + .5 * cv2.remap(D, J + a * (d - front), I, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REFLECT)
    v = kit.encode(kit.toned(np.maximum(v, 0), tone))                          # moved as it is shown: a glint would ring in plain light
    v = cv2.remap(v, J + a * (d - front), I, cv2.INTER_CUBIC, borderMode=cv2.BORDER_REFLECT)
    return (np.clip(v[8:-8, m:-m], 0, 1) * 255 + .5).astype(np.uint8)


left, right = view(-G.eye), view(G.eye)
pair = kit.fit(kit.strip([right, left], 16), w=2200)                           # crossed eyes: the right eye's picture stands left
page = np.zeros((pair.shape[0] + 96, 2200, 3), np.uint8)
page[:pair.shape[0]] = pair
page = kit.words(page, [(20, pair.shape[0] + 42, 'cross your eyes until three stand there, and look at the middle one', 28, kit.INK, 'ls'),
                        (20, pair.shape[0] + 78, f'one place, one lens, two sides of it. the depth is drawn {G.stronger:g} times as strong', 22, kit.DIM, 'ls')])
grey = [v.astype(np.float32) @ [.3, .59, .11] for v in (left, right)]
red = np.dstack([grey[0], grey[1], grey[1]]).clip(0, 255).astype(np.uint8)
files = [kit.save(G, 'crossed-eyes.jpg', page), kit.save(G, 'red-cyan.jpg', kit.fit(red, w=1800))]


def sway():
    for t in range(150):
        im = view(.8 * np.sin(2 * np.pi * t / 75))
        h, w = im.shape[:2]
        out = np.zeros((h + 44, w, 3), np.uint8)
        out[:h] = im
        yield kit.words(out, [(8, h + 28, 'the view walks from side to side inside the lens', 17, kit.DIM, 'ls')])


files.append(kit.film(G, 'sway', sway()))
change = float(np.mean(np.abs(sides[-2] - sides[1])[bright[..., 0] > .5])) if (bright > .5).any() else 0.
kit.done(G, 'captured light, moved by a depth map and parted by the side of the lens it crossed', *files,
         disc_grows_pixels_a_plane=r, apart_px=float(4 * r * G.eye * G.stronger * (front - np.percentile(D, 2))),
         glints_differ_by_stops=change)
