"""The tree of light: every bright thing of a picture, at every level, nested, with its measures.

A thing is a connected patch that is brighter than all that touches it. Raise a threshold through the picture and patches appear,
split and vanish; the tree keeps them all. The picture is EXACTLY the sum, over the things a pixel lies in, of the light each adds over the
one it sits on. So a gain for each thing is an edit of the picture, a gain of 1 is the picture itself, and no gain can make an edge where
the capture has none (it can only move the height of edges that are there).

Levels are steps of the injected noise model (one step = one standard deviation of a pixel), so 'height' reads in sigmas.

    t = Tree(lum, sigma_electrons)      build
    t.stat(field)                       mean of any field over each thing
    top = t.pick(cond)                  the largest things that satisfy cond, one row each
    out = t.regain(gain)                the new luminance for a gain per node
"""
import numba as nb
import numpy as np

FULL = 15871 / 0.4      # electrons at the sensor's white, ISO 100 (0.400 DN an electron, qf-sternocera.md)
READ = 3.0              # electrons, one site


def level(y, shots=2.0, step=1.0):
    """Luminance (1 = sensor white) to a count of standard deviations: 2 sqrt(e + 3/8 + r^2)."""
    n = FULL * shots
    v = 2 * np.sqrt(np.maximum(y, 0) * n + .375 + shots * READ ** 2)
    return np.clip((v - 2 * np.sqrt(.375 + shots * READ ** 2)) / step, 0, 65535).astype(np.uint16)


def unlevel(v, shots=2.0, step=1.0):
    n = FULL * shots
    z = 2 * np.sqrt(.375 + shots * READ ** 2)
    return ((v * step + z) ** 2 / 4 - .375 - shots * READ ** 2) / n


@nb.njit(cache=True)
def _build(L, w):
    n = L.size
    cnt = np.zeros(65537, np.int64)
    for i in range(n):
        cnt[L[i] + 1] += 1
    cnt = np.cumsum(cnt)
    order = np.empty(n, np.int32)
    for i in range(n):
        order[cnt[L[i]]] = i
        cnt[L[i]] += 1
    par = np.empty(n, np.int32)
    zp = np.full(n, -1, np.int32)
    rank = np.zeros(n, np.uint8)
    rep = np.empty(n, np.int32)          # the tree node a union-find root stands for
    h = n // w
    for k in range(n - 1, -1, -1):
        p = order[k]
        par[p] = p
        zp[p] = p
        rep[p] = p
        r = p
        y, x = p // w, p % w
        for d in range(8):
            yy = y + (-1, -1, -1, 0, 0, 1, 1, 1)[d]
            xx = x + (-1, 0, 1, -1, 1, -1, 0, 1)[d]
            if yy < 0 or xx < 0 or yy >= h or xx >= w:
                continue
            q = yy * w + xx
            if zp[q] < 0:
                continue
            while zp[q] != q:
                zp[q] = zp[zp[q]]
                q = zp[q]
            if q == r:
                continue
            par[rep[q]] = p
            if rank[q] > rank[r]:
                q, r = r, q
            zp[q] = r
            if rank[q] == rank[r]:
                rank[r] += 1
            rep[r] = p
    for k in range(n):                   # canonical: a pixel's parent is the first pixel of its level's patch
        p = order[k]
        q = par[p]
        if L[par[q]] == L[q]:
            par[p] = par[q]
    return par, order


@nb.njit(cache=True)
def _measure(L, par, order, w):
    """area, perimeter, moments, highest level; sums are over the whole patch, children included."""
    n = L.size
    h = n // w
    area = np.ones(n, np.int32)
    peri = np.zeros(n, np.int32)
    top = L.copy()
    sx = np.empty(n)
    sy = np.empty(n)
    sxx = np.empty(n)
    syy = np.empty(n)
    sxy = np.empty(n)
    for p in range(n):
        y, x = p // w, p % w
        sx[p], sy[p], sxx[p], syy[p], sxy[p] = x, y, float(x) * x, float(y) * y, float(x) * y
        c = 4
        for d in range(4):
            yy, xx = y + (-1, 1, 0, 0)[d], x + (0, 0, -1, 1)[d]
            if yy < 0 or xx < 0 or yy >= h or xx >= w:
                continue
            q = yy * w + xx
            if L[q] > L[p]:
                c -= 2
            elif L[q] == L[p] and q > p:
                c -= 2
        peri[p] = c
    for k in range(n - 1, 0, -1):
        p = order[k]
        q = par[p]
        if q == p:
            continue
        area[q] += area[p]
        peri[q] += peri[p]
        if top[p] > top[q]:
            top[q] = top[p]
        sx[q] += sx[p]
        sy[q] += sy[p]
        sxx[q] += sxx[p]
        syy[q] += syy[p]
        sxy[q] += sxy[p]
    return area, peri, top, sx, sy, sxx, syy, sxy


@nb.njit(cache=True)
def _sum(v, par, order):
    s = v.copy()
    for k in range(len(order) - 1, 0, -1):
        p = order[k]
        if par[p] != p:
            s[par[p]] += s[p]
    return s


@nb.njit(cache=True)
def _pick(ok, L, par, order):
    """thing[p] = the pixel index of the largest satisfying patch that holds p, or -1."""
    n = L.size
    t = np.full(n, -1, np.int32)
    for k in range(n):
        p = order[k]
        q = par[p]
        canon = q == p or L[q] != L[p]
        if q != p and t[q] >= 0:
            t[p] = t[q]
        elif canon and ok[p]:
            t[p] = p
    return t


@nb.njit(cache=True)
def _regain(g, H, L, par, order):
    """H[p]: light at the patch's own level. Returns the new light."""
    n = L.size
    o = np.empty(n, np.float32)
    for k in range(n):
        p = order[k]
        q = par[p]
        if q == p:
            o[p] = H[p]
        elif L[q] == L[p]:
            o[p] = o[q]
        else:
            o[p] = o[q] + g[p] * (H[p] - H[q])
    return o


@nb.njit(cache=True)
def _crisp(area, H, L, par, order, grow, ceil):
    """How many stops a patch keeps its outline: from its own level down to where its area has grown by `grow`, and up to where the
    largest patch inside it has shrunk by the same. A flake has a high wall round it, a glow has none."""
    n = L.size
    down = np.zeros(n, np.float32)
    heir = np.full(n, -1, np.int32)
    for k in range(n):
        p = order[k]
        q = par[p]
        if q == p or L[q] == L[p]:
            continue
        if heir[q] < 0 or area[p] > area[heir[q]]:
            heir[q] = p
    for k in range(n):
        p = order[k]
        q = par[p]
        if q == p or L[q] == L[p] or area[p] > ceil:
            continue
        r = q
        while par[r] != r and area[r] <= grow * area[p]:
            r = par[r]
        lo = H[r]
        r = p
        while heir[r] >= 0 and area[heir[r]] * grow >= area[p]:
            r = heir[r]
        down[p] = np.log2((H[r] + 1e-5) / (lo + 1e-5))
    return down


@nb.njit(cache=True)
def _best(score, area, L, par, order, ratio):
    """Keep a patch if no patch that shares most of its area (within `ratio`, above or below) scores higher."""
    n = L.size
    keep = score > 0
    for k in range(n):
        p = order[k]
        if not (score[p] > 0) or (par[p] != p and L[par[p]] == L[p]):
            keep[p] = False
            continue
        r = par[p]
        while area[r] <= ratio * area[p]:
            if score[r] >= score[p]:
                keep[p] = False
            elif score[r] < score[p]:
                keep[r] = False
            if par[r] == r:
                break
            r = par[r]
    return keep


@nb.njit(cache=True)
def _foot(rows, area, par, grow):
    """The largest patch round each picked one before its area jumps: the thing down to the foot of its wall."""
    o = rows.copy()
    for i in range(len(rows)):
        r = rows[i]
        a = area[r]
        while par[r] != r and area[par[r]] <= grow * a:
            r = par[r]
        o[i] = r
    return o


class Tree:
    def __init__(self, y, shots=2.0, step=1.0, stops=None, floor=1e-4):
        """step: sigmas a level; or stops=n: n levels a stop above `floor` (for things told by contrast, not by noise)."""
        self.h, self.w = y.shape
        self.shots, self.step = shots, step
        self.y = np.ascontiguousarray(y, np.float32)
        self.stops, self.floor = stops, floor
        self.L = (np.log2(1 + np.maximum(self.y, 0) / floor) * stops).astype(np.uint16).ravel() if stops else level(self.y, shots, step).ravel()
        self.par, self.order = _build(self.L, self.w)
        (self.area, self.peri, self.top, sx, sy, sxx, syy, sxy) = _measure(self.L, self.par, self.order, self.w)
        a = self.area.astype(float)
        self.cx, self.cy = (sx / a).astype(np.float32), (sy / a).astype(np.float32)
        vx, vy, c = sxx / a - (sx / a) ** 2 + 1 / 12, syy / a - (sy / a) ** 2 + 1 / 12, sxy / a - sx / a * sy / a
        d = np.sqrt((vx - vy) ** 2 / 4 + c * c)
        self.long = (4 * np.sqrt(np.maximum((vx + vy) / 2 + d, 0))).astype(np.float32)       # axes of the like ellipse, px
        self.short = (4 * np.sqrt(np.maximum((vx + vy) / 2 - d, 0))).astype(np.float32)
        self.angle = (.5 * np.arctan2(2 * c, vx - vy)).astype(np.float32)
        self.width = (2 * a / np.maximum(self.peri, 1)).astype(np.float32)                    # of a strip its width, of a disc its radius
        self.base = self.L[self.par]                                                          # level of what it sits on
        self.H = (floor * (2 ** (self.L / np.float32(stops)) - 1) if stops else unlevel(self.L.astype(np.float32), shots, step)).astype(np.float32)
        self.canon = (self.par != np.arange(self.L.size)) & (self.L[self.par] != self.L)

    def crisp(self, grow=1.6, ceil=200000):
        return _crisp(self.area, self.H, self.L, self.par, self.order, grow, ceil)

    def best(self, score, ratio=3.0):
        return _best(np.asarray(score, np.float32), self.area, self.L, self.par, self.order, ratio)

    def foot(self, rows, grow=1.6):
        ok = np.zeros(self.L.size, bool)
        ok[_foot(np.asarray(rows, np.int32), self.area, self.par, grow)] = True
        return self.pick(ok)

    def stat(self, f):
        return (_sum(np.asarray(f, np.float64).ravel(), self.par, self.order) / self.area).astype(np.float32)

    def total(self, f):
        return _sum(np.asarray(f, np.float64).ravel(), self.par, self.order)

    def pick(self, ok):
        """-> thing id per pixel (-1 = none), and the rows (node indices) of the picked things."""
        t = _pick(np.asarray(ok).ravel(), self.L, self.par, self.order)
        return t.reshape(self.h, self.w), np.unique(t[t >= 0])

    def spread(self, t, v, fill=1.0):
        """a value per picked thing (dict of arrays aligned with rows) onto all its patches."""
        o = np.full(self.L.size, fill, np.float32)
        rows, val = v
        lut = np.full(self.L.size, fill, np.float32)
        lut[rows] = val
        m = t.ravel() >= 0
        o[m] = lut[t.ravel()[m]]
        return o

    def regain(self, g):
        """New luminance. The part of a pixel under one level step is carried as a ratio, so g = 1 returns the input bit for bit."""
        o = _regain(np.asarray(g, np.float32).ravel(), self.H, self.L, self.par, self.order).reshape(self.h, self.w)
        H = self.H.reshape(self.h, self.w)
        same = o == H
        return np.where(same, self.y, self.y - H + o)
