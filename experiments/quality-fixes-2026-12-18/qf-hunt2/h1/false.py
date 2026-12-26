"""D (how odd a px looks) and F (how false it is) of a window, with its controls: measure.md.
    python -B false.py <subject>       writes <G>/h1/<subject>-<variant>.npz: the px with D >= 8 and what the shots say"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib
import sys
import time

import cv2
import numpy as np
from scipy import ndimage as nd

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat

OUT = pathlib.Path('G:/strehl-work/qf-hunt2/h1')
LUM = np.array([.2126, .7152, .0722], 'f4')
M1 = np.array([[.4122214708, .5363325363, .0514459929], [.2119034982, .6806995451, .1073969566], [.0883024619, .2817188376, .6299787005]], 'f4').T
M2 = np.array([[.2104542553, .793617785, -.0040720468], [1.9779984951, -2.428592205, .4505937099], [.0259040371, .4072456426, -.4329498111]], 'f4').T
TD, TF, TL = 8., 8., .25


def lab(rgb):
    """OKLab of linear light clipped to what a screen shows: L from 0 to 1, a and b times 100."""
    v = np.cbrt(np.clip(rgb, 0, 1) @ M1) @ M2
    v[..., 1:] *= 100
    return v


DEC = np.arange(256) / 255.
DEC = np.where(DEC <= .04045, DEC / 12.92, ((DEC + .055) / 1.055)**2.4).astype('f4')
light = lambda a: np.clip(a, 0, None) @ LUM


def odd(shown, rows=512):
    """[h, w] D and L of a picture as shown, 8 bit or linear."""
    h, w = shown.shape[:2]
    D, L = np.zeros((h, w), 'f4'), np.zeros((h, w), 'f4')
    for y in range(0, h, rows):
        a = max(y - 6, 0)
        c = shown[a:y + rows + 6]
        v = lab(DEC[c] if c.dtype == np.uint8 else c)
        q = np.clip(v[..., 1:] * 3 + 128, 0, 255).round().astype(np.uint8)
        m = (np.dstack([cv2.medianBlur(np.ascontiguousarray(q[..., i]), 9) for i in (0, 1)]).astype('f4') - 128) / 3
        n = min(rows, h - y)
        D[y:y + n], L[y:y + n] = np.hypot(*np.moveaxis(v[..., 1:] - m, 2, 0))[y - a:y - a + n], v[..., 0][y - a:y - a + n]
    return D, L


def near_light(shown):
    """The class: within 6 px a px shown at 0.4 or more, or at four times the middle light round it."""
    t = light(DEC[shown] if shown.dtype == np.uint8 else shown).astype('f4')
    q = np.clip(np.sqrt(np.clip(t, 0, 1)) * 255, 0, 255).astype(np.uint8)
    m = (cv2.medianBlur(q, 25) / 255.)**2
    return cv2.dilate(((t >= .4) | (t >= 4 * np.maximum(m, .004))).astype(np.uint8), np.ones((13, 13), np.uint8)) > 0


def places(on, score, least=2, most=60, narrow=6, apart=12):
    """[(rank score, x, y, px, narrow side)] of the flagged px that touch, the strongest first."""
    n, tag, st, _ = cv2.connectedComponentsWithStats(on.astype(np.uint8), connectivity=8)
    s = nd.sum(score, tag, np.arange(n))
    out, taken = [], {}
    for k in np.argsort(-s):
        if k == 0 or not least <= st[k, 4] <= most or min(st[k, 2], st[k, 3]) > narrow:
            continue
        x0, y0, w, h = st[k, :4]
        i, j = np.nonzero(tag[y0:y0 + h, x0:x0 + w] == k)
        c = score[y0 + i, x0 + j]
        x, y = x0 + (j * c).sum() / c.sum(), y0 + (i * c).sum() / c.sum()
        near = [p for u in (-1, 0, 1) for v in (-1, 0, 1) for p in taken.get((int(x // apart) + u, int(y // apart) + v), [])]
        if any(np.hypot(x - a, y - b) < apart for a, b in near):
            continue
        taken.setdefault((int(x // apart), int(y // apart)), []).append((x, y))
        out.append((float(s[k]), int(round(x)), int(round(y)), int(st[k, 4]), int(min(w, h))))
    return out


class Held:
    """The px of one picture that look odd, and the nearest colour that the shots hold."""

    def __init__(self, name, lin, shown, D=None, L=None, but=None):
        self.name, self.shown = name, shown
        D, L = odd(shown) if D is None else (D, L)
        self.i, self.j = np.nonzero((D >= TD) & (L >= TL))
        self.D, self.L = D[self.i, self.j], L[self.i, self.j]
        c = lin[self.i, self.j]
        self.y = light(c)
        t = shown[self.i, self.j]
        self.at = light(DEC[t] if t.dtype == np.uint8 else t)
        self.want = lab(np.clip(c, 0, None) * (self.at / np.maximum(self.y, 1e-6))[:, None])[:, 1:]
        n = len(self.i)
        self.F, self.A, self.which = np.full(n, 999, 'f4'), np.full(n, 999, 'f4'), np.full(n, -1, 'i2')
        self.cell = (np.minimum(self.i // 16, NEAR.shape[1] - 1), np.minimum(self.j // 16, NEAR.shape[2] - 1))
        self.but = None if but is None else but[self.cell]

    def meet(self, k, P, B3, B5):
        near = NEAR[k][self.cell]
        ok = np.ones(len(self.i), bool) if self.but is None else self.but != k
        best = np.full(len(self.i), 999, 'f4')
        H, W = P.shape[:2]
        for Q, di, dj in [(P, u, v) for u in (-1, 0, 1) for v in (-1, 0, 1)] + [(B3, 0, 0), (B5, 0, 0)]:
            s = np.clip(Q[np.clip(self.i + di, 0, H - 1), np.clip(self.j + dj, 0, W - 1)], 0, None)
            y = light(s)
            use = ok & (y >= self.y / 4)
            if use.any():
                g = lab(s[use] * (self.at[use] / np.maximum(y[use], 1e-6))[:, None])[:, 1:]
                best[use] = np.minimum(best[use], np.hypot(*(g - self.want[use]).T))
        self.A = np.minimum(self.A, best)
        up = near & (best < self.F)
        self.F[up], self.which[up] = best[up], k

    def save(self, s):
        np.savez_compressed(OUT / f'{s}-{self.name}.npz', i=self.i, j=self.j, D=self.D, L=self.L, F=self.F, A=self.A, which=self.which, shape=self.shown.shape[:2])


def nearest(s):
    """[plane, row, column] of 16 px cells: the shots near in focus. And the sharpest."""
    E = np.array(mat.energy(s))
    for k in range(len(E)):
        E[k] = cv2.blur(E[k], (3, 3))
    best = E.argmax(0)
    N = E >= .25 * E.max(0)
    k = np.arange(len(E))[:, None, None]
    return N | (abs(k - best) <= 2), best.astype('i2')


def tinted(kind, y, shape):
    """Red, violet or green at the light y."""
    c = np.array({'red': (1, .1, .1), 'violet': (.6, .1, 1), 'green': (.1, 1, .15)}[kind], 'f4')
    return c / (c @ LUM) * y[..., None]


def plant(s, lin, shown, n=200, margin=100):
    rng = np.random.default_rng(2512)
    lin, shown = lin.copy(), shown.copy()
    t = light(DEC[shown])
    hot = np.argwhere(t[margin:-margin, margin:-margin] >= .4) + margin if (t >= .4).sum() > 4000 else np.argwhere(t[margin:-margin, margin:-margin] >= np.quantile(t, .995)) + margin
    rows = []
    while len(rows) < n:
        i, j = hot[rng.integers(len(hot))] + rng.integers(-6, 7, 2)
        if t[i, j] < .03 or any(np.hypot(i - r[1], j - r[0]) < 30 for r in rows):
            continue
        size, kind = (1.5, 3, 5)[len(rows) % 3], ('red', 'violet', 'green')[(len(rows) // 3) % 3]
        y, x = np.mgrid[-4:5, -4:5]
        m = np.clip(size / 2 + .5 - np.hypot(x, y), 0, 1)[..., None]
        for a, dec in ((lin, False), (shown, True)):
            c = DEC[a[i - 4:i + 5, j - 4:j + 5]] if dec else a[i - 4:i + 5, j - 4:j + 5]
            c = c * (1 - m) + tinted(kind, light(c), None) * m
            a[i - 4:i + 5, j - 4:j + 5] = mat.show(c) if dec else c
        rows.append((j, i, size, ('red', 'violet', 'green').index(kind)))
    np.save(OUT / f'{s}-planted.npy', rows)
    return lin, shown


if __name__ == '__main__':
    mat.guard(1.6)
    s = sys.argv[1]
    NEAR, best = nearest(s)
    lin, shown = np.array(mat.finished(s)), np.array(mat.seen(s))
    H, W = lin.shape[:2]
    y1, y2 = cv2.blur(light(lin), (9, 9)), cv2.blur(light(DEC[shown]), (9, 9))
    kept = OUT / f'{s}-comp.npy'
    comp = np.load(kept) if kept.exists() else np.zeros_like(lin)
    M = np.array(mat.MATRIX[s], 'f4').T
    big = best.repeat(16, 0).repeat(16, 1)
    big = np.pad(big, ((0, H - big.shape[0]), (0, W - big.shape[1])), mode='edge')
    t0 = time.time()
    planes = range(mat.count(s))
    for k in planes:
        if kept.exists():
            break
        m = big == k
        if m.any():
            comp[m] = (mat.plane(s, k)[m] / mat.WHITE) @ M
    print('composite', time.time() - t0, flush=True)
    V = [Held('today', lin, shown), Held('clean', comp, mat.show(comp * (y2 / np.maximum(y1, 1e-5))[..., None]), but=best)]
    if not kept.exists():
        np.save(kept, comp)
    del comp, y1, y2, big
    V.append(Held('planted', *plant(s, lin, shown)))
    for d in (1, 2):
        a, b = lin.copy(), shown.copy()
        a[:, d:, 0], b[:, d:, 0] = lin[:, :-d, 0], shown[:, :-d, 0]
        V.append(Held(f'red{d}', a, b))
        del a, b
    for arm in ('today-no-layer', 'rule-no-layer'):
        V.append(Held(arm, np.array(mat.finished(s, arm)), np.array(mat.seen(s, arm))))
    del lin, shown
    print({v.name: len(v.i) for v in V}, time.time() - t0, flush=True)
    done = int((OUT / f'{s}-next.txt').read_text()) if (OUT / f'{s}-next.txt').exists() else 0      # a stopped run goes on
    for v in V if done else []:
        z = np.load(OUT / f'{s}-{v.name}.npz')
        v.F, v.A, v.which = z['F'], z['A'], z['which']
    for k in planes[done:]:
        P = (mat.plane(s, k) / mat.WHITE) @ M
        B3, B5 = cv2.blur(P, (3, 3)), cv2.blur(P, (5, 5))
        for v in V:
            v.meet(k, P, B3, B5)
        if k % 20 == 19:
            print(k, time.time() - t0, flush=True)
            for v in V:
                v.save(s)
            (OUT / f'{s}-next.txt').write_text(str(k + 1))
    for v in V:
        v.save(s)
