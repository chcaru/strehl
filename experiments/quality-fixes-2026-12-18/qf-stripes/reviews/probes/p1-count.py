"""Counts of the call on five finished pictures, and the first reviewer's measure (my own writing of it) on the same; which cells each has."""
from base import *
k3 = np.float32([-1, 2, -1]) / 4
def first(f, each=False, pure=.75, over=.02):
    """His rule on the mean of the roots; each=True asks each colour too."""
    a = pic(f); q = np.asarray(a[::23, ::23], np.float32); sc = float(np.percentile(((q / 65535) ** 1.1).mean(-1), 95)); got = {}; H = len(a)
    for y in range(0, H, 512):
        lo, hi = max(y - 8, 0), min(y + 520, H); v = (np.asarray(a[lo:hi], np.float32) / 65535) ** 1.1; L0 = cv2.blur(v.mean(-1), (9, 9))
        for c in [v.mean(-1)] + ([v[..., i] for i in range(3)] if each else []):
            for ax in (1, 0):
                h = cv2.filter2D(c, -1, k3[None] if ax else k3[:, None], borderType=cv2.BORDER_REFLECT_101); s = np.float32(1 - 2 * (np.arange(c.shape[ax]) % 2)); s = s[None] if ax else s[:, None]
                A = np.abs(cv2.blur(h * s, (9, 9))); Q = np.sqrt(np.maximum(cv2.blur(h * h, (9, 9)), 1e-12)); L = cv2.blur(c, (9, 9))
                i, j = np.nonzero(((A > over * np.maximum(L, 1e-4)) & (A > pure * Q) & (L0 > .12 * sc))[4::8, 4::8])
                for y_, x_ in zip(i, j):
                    p = (int(x_ * 8 + 4), int(y_ * 8 + 4 + lo)); got[p] = max(got.get(p, 0), float(A[y_ * 8 + 4, x_ * 8 + 4] / max(L[y_ * 8 + 4, x_ * 8 + 4], 1e-4)) * 100)
    return got
if __name__ == '__main__':
    res = {}
    for n, f in (('chosen', CH), ('newer', NEW), ('candidate', CAND), ('beetle chosen', BCH), ('beetle newer', BNEW)):
        s = stripes(pic(f)); his = first(f); each = first(f, True); mine = {(c['x'], c['y']): c for c in s.cells}
        near = lambda p, b: any((p[0] + i, p[1] + j) in b for i in (-8, 0, 8) for j in (-8, 0, 8))
        only = [c for p, c in mine.items() if not near(p, his)]
        res[n] = {'cells': s.cells, 'places': s.places, 'his': [[*p, v] for p, v in his.items()]}
        print(f'{n}: call {s.count} ({s.share:.3%}) in {len(s.places)} places, chance {s.chance}, middle {s.middle:.1f}; first measure {len(his)}; the same rule in each colour {len(each)} | the call\'s near his {sum(near(p, his) for p in mine)}, his near the call\'s {sum(near(p, mine) for p in his)}; near the each-colour rule {sum(near(p, each) for p in mine)}'
              f' | strength quarters: shared {np.percentile([c["strength"] for p, c in mine.items() if near(p, his)] or [0], [25, 50, 75]).round(1)} call only {np.percentile([c["strength"] for c in only] or [0], [25, 50, 75]).round(1)}; steps of 255, middle: {np.median([c["steps"] for c in s.cells] or [0]):.1f}', flush=True)
    json.dump(res, open(R / 'out/counts.json', 'w'))
