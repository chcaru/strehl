"""h2: the causes, from arrays that exist.

    python cause.py mattes    what the finishing agents' own mattes hold at the hairs and crumbs that are cut or gone
    python cause.py glow      light on the ground beside an edge: the single sharp shot against the merge, in the kept windows
    python cause.py lobe      the orange lobes of the jewel beetle: master light, Develop without a key, chosen picture, along a line outwards
"""
import pathlib
import sys
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
from hunt import K, mat                       # noqa: E402
from look import chosen, lying                # noqa: E402
import cv2                                    # noqa: E402
import numpy as np                            # noqa: E402

DN = 14848.


def mattes():
    b = np.load('G:/strehl-work/agent-develop-sternocera/m/hits/mask4.npy', mmap_mode='r')
    q = np.load('G:/strehl-work/agent-develop-scarab/alpha.npy', mmap_mode='r')
    print('beetle matte', b.shape, 'scarab matte', q.shape)
    for s, x, y in (('beetle', 2334, 1630), ('beetle', 1910, 2306), ('beetle', 474, 6454), ('beetle', 918, 3970), ('beetle', 446, 8108),
                    ('scarab', 3694, 6550), ('scarab', 3602, 6634), ('scarab', 4790, 6806), ('scarab', 2402, 8178), ('scarab', 3870, 6390), ('scarab', 4513, 6865), ('scarab', 1702, 2570)):
        r = 40
        m = np.clip(mat.linear(s, x - r, y - r, 2 * r, 2 * r), 0, 1) * DN
        l = m.max(-1)
        fine = cv2.GaussianBlur(l, (0, 0), 1.2) - cv2.GaussianBlur(l, (0, 0), 6)
        c = K.code(chosen(s, x, y, 2 * r)).max(-1)
        a = (np.asarray(b[(y - r) // 4:(y + r) // 4, (x - r) // 4:(x + r) // 4]).repeat(4, 0).repeat(4, 1) if s == 'beetle' else np.asarray(q[y - r:y + r, x - r:x + r]) / 255.)
        k = (fine > max(3 * 1.48 * np.median(np.abs(fine)), .25 * np.percentile(fine, 99.5))) & (c <= 2)
        print(s, (x, y), 'thing cut: %d px, light %.0f DN over ground %.0f DN, matte there %.2f, where the picture shows %.2f' % (
            k.sum(), np.median(l[k]) if k.any() else 0, np.percentile(l, 5), a[k].mean() if k.any() else 0, a[c > 12].mean() if (c > 12).any() else 0), flush=True)


def glow():
    """Rows across an edge that stands before open ground. Out: the light above the level 100 px out, at 8, 16, 32 and 48 px from the edge."""
    for s, x, y, w, h, side in (('scarab', 4540, 5120, 300, 160, 1), ('scarab', 4500, 5400, 300, 160, 1), ('beetle', 5400, 3380, 260, 260, 0)):
        k = mat.sharp(s, x + w // 2 - 100 * side, y + h // 2, 3)
        a, c = mat.shot(s, k, x, y, w, h).sum(-1) * DN, mat.linear(s, x, y, w, h).sum(-1) * DN
        if not side:                                       # the edge lies below: turn it to the right
            a, c = np.rot90(a), np.rot90(c)
        g = cv2.GaussianBlur(c.astype('f4'), (0, 0), 2)
        e = np.array([np.flatnonzero(r > .25 * np.percentile(r, 95))[-1] for r in g])
        out = {}
        for n, p in (('shot', a), ('merge', c)):
            v = np.array([[np.median(p[i, e[i] + d:e[i] + d + 6]) if e[i] + d + 6 < p.shape[1] else np.nan for d in (6, 14, 30, 46, 90)] for i in range(p.shape[0])])
            out[n] = np.nanmedian(v, 0)
        print(s, (x, y), 'plane', k, 'edge at', int(np.median(e)), 'sum of the three colours, DN at 8, 16, 32, 48, 92 px out: shot', np.round(out['shot'], 1).tolist(), 'merge', np.round(out['merge'], 1).tolist(), flush=True)


def lobe():
    for x, y, dx, dy in ((6035, 5065, 1, 0), (620, 5165, -1, 0), (4470, 2080, 1, -.6), (30, 5880, 1, 0), (6275, 2868, -1, 0)):
        m, d = lying(K.master('sternocera'), x, y, 360), lying(K.dev('sternocera', 'off'), x, y, 360)
        c = chosen('beetle', x, y, 360)
        m = cv2.blur(np.ascontiguousarray(m), (5, 5)).max(-1) * DN
        d, c = K.code(d).max(-1), K.code(c).max(-1)
        t = np.arange(0, 150, 10)
        i, j = (180 + t * dy).astype(int), (180 + t * dx).astype(int)
        print((x, y), 'towards', (dx, dy), 'every 10 px: master DN', np.round(m[i, j]).astype(int).tolist(), '| Develop', d[i, j].tolist(), '| chosen', c[i, j].tolist(), flush=True)


if __name__ == '__main__':
    mat.guard()
    globals()[sys.argv[1]]()
