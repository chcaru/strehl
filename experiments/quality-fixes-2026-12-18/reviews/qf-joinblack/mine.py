"""The joining of one plane written again for this review, from the engine's source and not from the lane's made_again.py.
    python -B mine.py            holds it against the engine's own planes at the lane's three places, today and with the mend"""
import ctypes
import json
import pathlib
import sys
import threading
import time

import numpy as np

OUT = pathlib.Path('G:/strehl-work/qf-joinblack/out')
PIN, FULL, BLACK = 16381, 15871., 512.
GAIN, READ2 = .40400001406669617, 1.7795560359954834                            # the injected model: variance = READ2 + GAIN * light


def guard(gb=6):
    """Ends this job if it takes more than `gb` of commit."""
    class C(ctypes.Structure):
        _fields_ = [('size', ctypes.c_ulong), ('faults', ctypes.c_ulong)] + [(n, ctypes.c_size_t) for n in ('peak_real', 'real', 'a', 'b', 'c', 'd', 'commit', 'peak_commit')]
    k = ctypes.windll.kernel32
    k.GetCurrentProcess.restype = ctypes.c_void_p
    c = C(size=ctypes.sizeof(C))

    def look():
        while True:
            ctypes.windll.psapi.GetProcessMemoryInfo(ctypes.c_void_p(k.GetCurrentProcess()), ctypes.byref(c), c.size)
            guard.peak = c.peak_commit / 2 ** 30
            if c.commit > gb * 2 ** 30:
                print('GUARD: over %g GB, ended' % gb, flush=True)
                import os
                os._exit(9)
            time.sleep(.2)
    threading.Thread(target=look, daemon=True).start()


def noise(v):
    return np.sqrt(READ2 + GAIN * np.maximum(v, 0))


def ramp(raw):
    u = np.clip(((raw - BLACK) / FULL - .75) / .15, 0, 1)
    return u * u * (3 - 2 * u)


def whole(v):
    return np.maximum(np.floor(v + .5), 0)


def weights(f):
    return [((-.5 * f + 1) * f - .5) * f, (1.5 * f - 2.5) * f * f + 1, ((-1.5 * f + 2) * f + .5) * f, (.5 * f - .5) * f * f]


class Shots:
    """One exposure's four shots: at each photosite its three colours (two greens meaned), the brightest code, each colour's own brightest code."""

    def __init__(self, shots, offsets, gains, residuals):
        n, h, w = shots.shape
        yy, xx = np.mgrid[:h, :w]
        self.colour = np.zeros((3, h, w))
        self.top = np.zeros((h, w))
        self.own = np.zeros((3, h, w))
        move = np.zeros((2, 3, h, w))
        for s, (ox, oy), g, r in zip(shots, offsets, gains, residuals or [(0, 0)] * 4):
            y, x = np.clip(yy + oy, 0, h - 1), np.clip(xx + ox, 0, w - 1)
            code = s[y, x].astype(float)
            c = y % 2 + x % 2
            self.top = np.maximum(self.top, code)
            for q in range(3):
                m = c == q
                part = .5 if q == 1 else 1.
                self.colour[q][m] += part * (code[m] - BLACK) / g
                self.own[q][m] = np.maximum(self.own[q][m], code[m])
                move[0, q][m] += part * r[0]
                move[1, q][m] += part * r[1]
        c = self.colour
        self.put = c + move[0] * (np.roll(c, -1, 2) - np.roll(c, 1, 2)) / 2 + move[1] * (np.roll(c, -1, 1) - np.roll(c, 1, 1)) / 2


def pull(a, x, y):
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    wx, wy = weights(x - fx), weights(y - fy)
    return sum(wy[j] * sum(wx[i] * a[fy - 1 + j, fx - 1 + i] for i in range(4)) for j in range(4))


def most(a, x, y, lo, hi, f=np.maximum):
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    out = a[fy + lo, fx + lo]
    for j in range(lo, hi + 1):
        for i in range(lo, hi + 1):
            out = f(out, a[fy + j, fx + i])
    return out


class Place:
    def __init__(self, folder, plane):
        d = OUT / folder
        a = json.loads((d / 'shots.json').read_text())['joined']
        self.x, self.y, w, h = a['cut']
        self.sites, n = a['sites'], a['planes']
        self.shape = n, h, w
        f = lambda name: np.fromfile(d / ('%s-%d.f32' % (name, plane)), '<f4')
        self.engine, self.engine_long = f('joined').reshape(n, h, w), f('base').reshape(n, h, w)
        self.near = np.fromfile(d / ('near-%d.u8' % plane), 'u1').reshape(n, h, w) % 2 == 1
        how = [t for t in a['read_from'] if t['plane'] == plane][0]
        codes, at, self.exp = np.fromfile(d / ('groups-%d.u16' % plane), '<u2'), 0, []
        for k in ('base', 'short'):
            X, Y, W, H = how[k]['rect']
            g = how[k]['group']
            self.exp.append(Shots(codes[at:at + 4 * W * H].reshape(4, H, W), g['offsets'], g['gains'], g['residuals']))
            at += 4 * W * H
        p = f('pulls').astype(float).reshape(2, n, h, w, 2)
        self.at = [(p[k, ..., 0] + 2 * self.x - X, p[k, ..., 1] + 2 * self.y - Y) for k in (0, 1)]
        self.ratio = [t['ratio'] for t in a['told'] if t['plane'] == plane and t['arm'] == 'joined'][0]
        self.work()

    def each(self, f):
        return np.stack([f(p, c) for p, (_, _, c) in enumerate(self.sites)])

    def work(self):
        """What both ways of joining read."""
        L, S = self.exp
        (lx, ly), (sx, sy) = self.at
        self.long = self.each(lambda p, c: whole(pull(L.put[c], lx[p], ly[p])))
        self.long_bare = self.each(lambda p, c: pull(L.put[c], lx[p], ly[p]))
        self.short_bare = self.each(lambda p, c: pull(S.put[c], sx[p], sy[p]))
        self.short = self.ratio * np.where(np.arange(len(self.sites))[:, None, None] < 4, self.short_bare, whole(self.short_bare))
        self.window = self.each(lambda p, c: most(L.top, lx[p], ly[p], -3, 4))
        self.four = self.each(lambda p, c: most(L.top, lx[p], ly[p], 0, 1))
        self.four_own = self.each(lambda p, c: most(L.own[c], lx[p], ly[p], 0, 1))
        self.sixteen_own = self.each(lambda p, c: most(L.own[c], lx[p], ly[p], -1, 2))
        self.low = np.maximum(self.each(lambda p, c: most(L.colour[c], lx[p], ly[p], 0, 1, np.minimum)), 0)
        self.high = np.maximum(self.each(lambda p, c: most(L.colour[c], lx[p], ly[p], 0, 1)), 0)
        self.low16 = self.each(lambda p, c: most(L.colour[c], lx[p], ly[p], -1, 2, np.minimum))
        self.high16 = self.each(lambda p, c: most(L.colour[c], lx[p], ly[p], -1, 2))
        self.pinned16 = self.each(lambda p, c: most(L.top, lx[p], ly[p], -1, 2)) >= PIN

    def today(self):
        w = ramp(self.window)
        return self.long * (1 - w) + self.short * w

    def mend(self, open_from=PIN, build='last', own=False):
        """`build`: 'last' (fc5af7c4c) or 'before' (656f43c11, the most of the four always bounds unless one is at the pin)."""
        code = self.four_own if own else self.four
        w = ramp(code)
        long = np.clip(self.long, self.low, self.high)
        short = np.maximum(self.short, self.low)
        shut = code < open_from if build == 'before' else (w < 1) | ((self.window >= PIN) & (code < PIN))
        short = np.where(shut, np.minimum(short, self.high), short)
        return np.where(ramp(self.window) > 0, long * (1 - w) + short * w, self.long)

    def lineA(self, v, n=4):
        hi = np.where(self.pinned16, np.inf, self.high16)
        return self.near & (v < self.low16 - n * noise(self.low16)), self.near & (v > hi + n * noise(np.where(np.isfinite(hi), hi, 0)))

    def lay(self, v):
        n, h, w = self.shape
        out = np.zeros((2 * h, 2 * w, 3), v.dtype)
        for p, (dx, dy, c) in enumerate(self.sites):
            out[dy::2, dx::2, c] = v[p]
        return out


PLACES = (('s126', 126, 's126m'), ('s95', 95, 's95m'), ('b99', 99, 'b99m'))

if __name__ == '__main__':
    guard()
    for f, k, m in PLACES:
        P, M = Place(f, k), Place(m, k)
        for name, mine, engine in (('long alone', P.long, P.engine_long), ('today', P.today(), P.engine), ('the mend', P.mend(), M.engine)):
            d = np.abs(mine - engine)
            print('%-5s %-10s alike within 0.01 DN %.4f, most %.2f DN, sites off by over 1 %% and 2 DN: %d' % (f, name, (d < .01).mean(), d.max(), ((d > 2) & (d > .01 * engine)).sum()))
        for name, v in (('today', P.today()), ('long alone', P.long), ('mend', P.mend()), ('the build before', P.mend(build='before'))):
            a, b = P.lineA(v)
            print('      line A, %-16s under %4d over %4d' % (name, a.sum(), b.sum()))
