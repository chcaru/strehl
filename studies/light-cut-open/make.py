"""The planes of one place cut open along a line. A glint is a beam that narrows, crosses at the skin and opens again: it is all
there in the planes that a merge throws away. `light_kept` tests it: spread or crossed, the light of a plane stays the same."""
import pathlib
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
import kit                                                                              # noqa: E402
import cv2                                                                              # noqa: E402
import numpy as np                                                                      # noqa: E402

G = kit.given(__file__, x=0, y=0, side=860, lens_at='last', film=True)
W = kit.Planes(G.planes, G.turn, G.master, least=40)
B, (i0, j0) = kit.block(W, G.side, (G.x, G.y))
K, H, V, _ = B.shape
whole = W.merge[i0:i0 + H, j0:j0 + V]
ground = np.percentile(B[::4, ::8, ::8].astype(np.float32).reshape(-1, 3), 3, axis=0)
means = np.array([p[..., 1].astype(np.float32).mean() for p in B]) - ground[1]
up = 1 if G.lens_at == 'last' else -1                                          # the lens is at the top of the page
shine = kit.level(np.maximum(W.seen(whole), 0))
row = int(np.argmax(np.sort(shine[60:-60], 1)[:, -V // 20:].mean(1))) + 60      # the richest line, unless a place was named
if G.y:
    row = int(np.clip((G.y - W.w.where(2 * i0, 2 * j0)[1]) / 2, 2, H - 3))
photo = kit.toned(W.seen(whole - ground), kit.exposure(W.seen(whole), 97, 1.4))
gain = kit.exposure(W.seen(B[::6, row].astype(np.float32) - ground), 97, 1.1)


def cut(y):
    i, f = int(y), y - int(y)
    a = sum(w * B[:, min(max(i + o, 0), H - 1)].astype(np.float32)
            for o, w in ((-1, .25 * (1 - f)), (0, .5 * (1 - f) + .25 * f), (1, .25 * (1 - f) + .5 * f), (2, .25 * f)))
    v = np.maximum(W.seen(a - ground), 0) * gain
    n = v.max(-1, keepdims=True)
    t = n ** 1.3
    return (v / np.maximum(n, 1e-9) * t / (1 + t))[::-up]


def page(y, w, tall=.62):
    m, top, high, low = w // 24, w // 40, int(w * .50), int(w * tall)
    q = (w - 2 * m) / V
    out = np.zeros((top + high + top // 2 + low + int(w * .085), w, 3), np.uint8)
    M = np.float32([[1 / q, 0, 0], [0, 1 / q, y - high / 2 / q]])
    out[top:top + high, m:w - m] = kit.u8(cv2.warpAffine(photo, M, (w - 2 * m, high), flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP))
    b = top + high + top // 2
    out[b:b + low, m:w - m] = kit.u8(np.clip(cv2.resize(cut(y), (w - 2 * m, low), interpolation=cv2.INTER_CUBIC), 0, 1))
    l = top + high // 2
    out[l, m:w - m] = (out[l, m:w - m] * .45 + 115).astype(np.uint8)
    rows = [([(x, l), (x + m * .5, l)], kit.INK, 1) for x in (m * .4, w - m * .9)]
    for k in range(0, K, 10):
        at = b + low - (k + .5) / K * low if up > 0 else b + (k + .5) / K * low
        rows += [([(x - m * (.4 if k % 50 == 0 else .2), at), (x, at)], kit.HAIR, 1) for x in (m - 4,)]
    s, e = w / 50, b + low
    return kit.words(kit.lines(out, rows), [
        (m, e + s * 1.5, f'above: the skin in focus. below: its {K} planes, cut open along the line. up is the lens', s, kit.INK, 'ls'),
        (m, e + s * 3.0, 'captured light, placed and toned. drawn: the line, the ticks, these words. a tick is ten planes', s * .86,
         kit.DIM, 'ls')])


files = [kit.save(G, 'light-cut-open.jpg', page(row, 1900))]
if G.film:
    a, b = (max(.12 * H, row - .3 * H), min(.88 * H, row + .3 * H)) if not G.y else (.2 * H, .8 * H)
    files.append(kit.film(G, 'light-cut-open', (page(a + (b - a) * (.5 - .5 * np.cos(np.pi * n / 300)), 1080) for n in range(301))))
kit.done(G, 'captured light, placed and toned; the line, the ticks and the words are drawn; the depth has no scale', *files, planes=K,
         light_kept=float(1 - means.std() / means.mean()), line_at_y=int(W.w.where(0, 0)[1] + 2 * (i0 + row)),
         corner=[int(v) for v in W.w.where(2 * i0, 2 * j0)])
