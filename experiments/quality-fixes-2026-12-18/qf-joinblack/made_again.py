"""One joined plane made again from the shots that `strehl shots --joined --members --shorter` wrote, by the engine's own steps, so that a step can be left out or changed:
    from made_again import Plane; P = Plane(folder, plane); P.joined()      the engine's joined plane, by the fold's twelve planes
Arrays are [plane, row, column] of the cut; light is DN of the long exposure, black taken off."""
import json
import pathlib

import numpy as np

PIN, FULL, WIDEN = 16381, 15871., 2


def cubic(f):
    f2, f3 = f * f, f * f * f
    return np.stack([-.5 * f3 + f2 - .5 * f, 1.5 * f3 - 2.5 * f2 + 1, -1.5 * f3 + 2 * f2 + .5 * f, .5 * f3 - .5 * f2], -1)


class Group:
    """Four shots at one exposure, as the engine gathers from them (hits mended, a refused group rebuilt, a ladder fused): `light[c]` is colour c at every photosite of the cut, `raw` the brightest sample of each photosite. A lone shot (`how` None) is refused: its colours are worked out from neighbours, another road."""

    def __init__(self, members, how, black, gain=1.0, moved=True):
        self.x0, self.y0, w, h = how['rect']
        g = how['group']
        assert g, 'a lone shot'
        y, x = np.mgrid[0:h, 0:w]
        out, raw, res = np.zeros((3, h, w)), np.zeros((h, w)), np.zeros((3, 2, h, w))
        self.own = np.zeros((3, h, w))                                             # the brightest sample of the colour itself
        for k, (ox, oy) in enumerate(g['offsets']):
            yy, xx = np.clip(y + oy, 0, h - 1), np.clip(x + ox, 0, w - 1)
            s = members[k][yy, xx].astype(np.float64)
            raw = np.maximum(raw, s)
            c = (yy % 2) + (xx % 2)                                                # the cut begins at a red site
            v = (s - black) / g['gains'][k]
            r = g['residuals'][k] if g['residuals'] else (0, 0)
            for q in range(3):
                at, half = c == q, .5 if q == 1 else 1
                out[q][at] += v[at] * half
                self.own[q][at] = np.maximum(self.own[q][at], s[at])
                for a in (0, 1):
                    res[q][a][at] += r[a] * half
        dx = (np.roll(out, -1, 2) - np.roll(out, 1, 2)) / 2
        dy = (np.roll(out, -1, 1) - np.roll(out, 1, 1)) / 2
        self.bare, self.raw = out, raw
        self.light = out + res[:, 0] * dx + res[:, 1] * dy if moved else out       # the shots' small shifts put right to first order


def pull(light, x, y):
    """Catmull-Rom at (x, y) of the cut."""
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    wx, wy = cubic(x - fx), cubic(y - fy)
    out = 0
    for j in range(4):
        for i in range(4):
            out = out + wy[..., j] * wx[..., i] * light[fy - 1 + j, fx - 1 + i]
    return out


def widest(raw, x, y, r):
    """The brightest sample in the pull's own window, widened by r."""
    fx, fy = np.floor(x).astype(int), np.floor(y).astype(int)
    out = np.zeros(fx.shape)
    for j in range(-1 - r, 3 + r):
        for i in range(-1 - r, 3 + r):
            out = np.maximum(out, raw[fy + j, fx + i])
    return out


def steps(v):
    """Whole steps of the sensor, never under black, as the engine keeps a gathered sample."""
    return np.maximum(np.floor(v + .5), 0)


def ramp(raw, black):
    u = np.clip(((raw - black) / FULL - .75) / .15, 0, 1)
    return u * u * (3 - 2 * u)


class Plane:
    def __init__(self, folder, plane, moved=True):
        folder = pathlib.Path(folder)
        self.about = a = json.loads((folder / 'shots.json').read_text())
        told = [t for t in a['joined']['told'] if t['plane'] == plane and t['arm'] == 'joined'][0]
        how = [t for t in a['joined']['read_from'] if t['plane'] == plane][0]
        x, y, w, h = self.cut = a['joined']['cut']
        self.sites, n = a['joined']['sites'], a['joined']['planes']
        read = lambda name, k: np.fromfile(folder / ('%s-%d.f32' % (name, plane)), '<f4').reshape(k, n, h, w)
        self.today, self.alone = read('joined', 1)[0], read('base', 1)[0]
        self.low, self.high, self.under, self.over = read('bounds', 4)
        self.near = np.fromfile(folder / ('near-%d.u8' % plane), 'u1').reshape(n, h, w) % 2 == 1
        pulls = np.fromfile(folder / ('pulls-%d.f32' % plane), '<f4').astype(np.float64).reshape(-1, n, h, w, 2)
        data, self.groups, at = np.fromfile(folder / ('groups-%d.u16' % plane), '<u2'), [], 0
        for g in (how['base'], how['short']):
            if g is None:
                continue
            _, _, gw, gh = g['rect']
            k = 4 if g['group'] else 1
            self.groups.append((data[at:at + k * gw * gh].reshape(k, gh, gw), g))
            at += k * gw * gh
        self.black = a['black']
        self.base = Group(*self.groups[0], self.black, moved=moved)
        self.short = Group(*self.groups[1], self.black, moved=moved) if len(self.groups) > 1 and self.groups[1][1]['group'] else None
        self.ratio = told['ratio']
        self.at = [[p[..., 0] + 2 * x - self.base.x0, p[..., 1] + 2 * y - self.base.y0] for p in pulls]
        noise = [np.array(a['noise'])[k] for k in (0, 1, 3)]                       # R, G1, B: dark, light
        self.noise = noise

    def pulled(self, k, light, whole=lambda v, p: v):
        """`light` of group k at every site: [plane, row, column]."""
        return np.stack([whole(pull(light[c], self.at[k][0][p], self.at[k][1][p]), p) for p, (_, _, c) in enumerate(self.sites)])

    def weight(self, widen=WIDEN):
        return np.stack([ramp(widest(self.base.raw, self.at[0][0][p], self.at[0][1][p], widen), self.black) for p in range(len(self.sites))])

    def joined(self, widen=WIDEN):
        base = self.pulled(0, self.base.light, lambda v, p: steps(v))
        short = self.pulled(1, self.short.light, lambda v, p: v if p < 4 else steps(v))
        w = self.weight(widen)
        return base * (1 - w) + self.ratio * short * w

    def faults(self, v, noises=4):
        """Sites near a clipped photosite under, and over, what the shots hold."""
        return self.near & (v < self.low - noises * self.under), self.near & (v > self.high + noises * self.over)

    def full(self, planes):
        """The planes laid out at full size, [row, column, colour]."""
        _, h, w = planes.shape
        out = np.zeros((2 * h, 2 * w, 3))
        for p, (dx, dy, c) in enumerate(self.sites):
            out[dy::2, dx::2, c] = planes[p]
        return out
