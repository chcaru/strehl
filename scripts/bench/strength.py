"""How strongly a picture draws against its own single shots, by size of detail: drawing(w, picture, sizes=True).

The power that the picture shares with each of two sharp shots, over the power that the two share with each other. The two share no
noise, so theirs falls out. The form is that of the green scarab's lane and of its review (experiments/quality-fixes-2026-12-18), and
the shots are chosen as `judge` chooses them. The controls run each time, on the same cells."""
import json
import pathlib

import cv2
import numpy as np

SIZES = {'finest': (0, .8), 'fine': (.8, 1.6), 'middle': (1.6, 3.2), "judge's": (1.2, float(np.hypot(1.2, 1.5)))}      # a blur less a blur
LOOSE, NEAR = 10, .25           # planes before and behind the pair; blurred light that passes has so much of the drawing there too
HOT, ROUND, LEFT = 4, 10, .4    # a glint: so many times the light round it, with so many px round it; a cell counts with so much left
SOFT, STRONG = .7, 1.1          # the known blur, px, and the known strength
NOTHING, LESS, MORE, NEAR_ENOUGH = .05, .98, .02, .03       # what the controls may read: flat, blurred, grain more, stronger off
OWN = .1                        # by so much the grain of the two shots themselves may lift the figure, or it is withheld
PARTED = .8                     # the two shots differ much where the weaker draws less than this of the stronger
FEW = 20                        # cells, or nothing is said of a group


def _blur(a, s):
    return cv2.GaussianBlur(np.ascontiguousarray(a, np.float32), (0, 0), s, borderType=cv2.BORDER_REPLICATE)


def bands(v):
    b = {s: _blur(v, s) for s in {q for p in SIZES.values() for q in p} if s} | {0: v}
    return {n: b[lo] - b[hi] for n, (lo, hi) in SIZES.items()}


def wave_of(size):
    """The wave, in px, that a size weighs most: measured on its own filter."""
    lo, hi = SIZES[size]
    f = np.arange(1, 1000) / 2000
    g = np.exp(-2 * (np.pi * lo * f) ** 2) - np.exp(-2 * (np.pi * hi * f) ** 2)
    return float(1 / f[g.argmax()])


def body(g):
    """The light round each pixel, without its glints: the middle of blocks of 32 px, the most of 3 x 3 of them."""
    b = min(32, *g.shape)
    h, w = (n // b for n in g.shape)
    m = np.median(g[:h * b, :w * b].reshape(h, b, w, b).swapaxes(1, 2).reshape(h, w, -1), -1).astype(np.float32)
    m = cv2.dilate(m, np.ones((3, 3), np.uint8))
    y, x = (((np.arange(n) + .5) / b - .5).astype(np.float32) for n in g.shape)
    return np.maximum(cv2.remap(m, np.tile(x, (len(y), 1)), np.tile(y[:, None], (1, len(x))), cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE), 2)


class Grid:
    """Cells on the picture's own multiples of `c` px, so that two places of one picture have the same ones."""

    def __init__(self, w, c):
        (x0, y0), (h, wide) = w.where(0, 0), w.shape
        self.c, self.i0, self.j0 = c, -(-y0 // c), -(-x0 // c)
        self.shape = ny, nx = (y0 + h) // c - self.i0, (x0 + wide) // c - self.j0
        if min(self.shape) < 1:
            raise ValueError(f'the place holds no whole cell of {c} pixels')
        self.on = np.s_[self.i0 * c - y0:(self.i0 + ny) * c - y0, self.j0 * c - x0:(self.j0 + nx) * c - x0]
        self._w = w

    def mean(self, a):
        (ny, nx), c = self.shape, self.c
        return a[self.on].reshape(ny, c, nx, c).mean((1, 3), dtype=np.float64)

    def spread(self, a):
        return a.repeat(self.c, 0).repeat(self.c, 1)

    def where(self, i, j):
        """The middle of a cell in the whole upright picture."""
        return int((j + self.j0) * self.c + self.c // 2), int((i + self.i0) * self.c + self.c // 2)

    def off(self, edge):
        """The cells whose middle lies `edge` px or more from a cut edge of what was kept. The picture's own edge is no cut."""
        from . import _upright
        w = self._w
        if not hasattr(w, '_place'):
            return np.ones(self.shape, bool)
        left, top, wide, high = _upright(w._rect, w._size, w.turn)
        W, H = w._size[::-1] if w.turn % 2 else w._size
        (x, _), (_, y) = self.where(0, np.arange(self.shape[1])[0]), self.where(0, 0)
        x, y = x + np.arange(self.shape[1]) * self.c, y + np.arange(self.shape[0]) * self.c
        fits = lambda v, a, b, end: ((a <= 0) | (v - a >= edge)) & ((b >= end) | (b - v >= edge))
        return fits(y, top, top + high, H)[:, None] & fits(x, left, left + wide, W)[None]


def green_of(w, k):
    """The green of plane k over the place. Of a kept window only that third of its file is read."""
    if not hasattr(w, 'folder') or len(w.about['sites']) != 12:
        light = w._both(k)[0]
        if light.ndim != 3:
            raise ValueError('drawing is judged in green at every pixel, which a stack of single shots does not give')
        return np.ascontiguousarray(light[..., 1])
    from . import _upright
    from .judge import _green
    left, top, *_ = _upright(w._rect, w._size, w.turn)
    x, y = w.where(0, 0)
    h, wide = w.shape
    return np.ascontiguousarray(_green(w, k)[y - top:y - top + h, x - left:x - left + wide])


def steady(w):
    from .judge import _steady
    return _steady(w if hasattr(w, 'about') else type('', (), {'about': getattr(w, 'about', {})}))


class Shots:
    """The two shots of each cell that share the most drawing, laid together in steady light, where a photosite's noise is 1."""

    def __init__(self, w, c, glints):
        from .drawing import _band, _white
        from .judge import SAME
        self.grid, self.bend, n = Grid(w, c), steady(w), len(w.numbers)
        if n < 2:
            raise ValueError('drawing is what two shots share, and this window holds one')
        grid, about = self.grid, getattr(w, 'about', {})
        self.white = about.get('white', 15360.) - about.get('black', 512.)
        self.keep = np.ones(w.shape, np.float32)
        if not glints:
            whole = np.ascontiguousarray(w.whole[..., 1])
            over = (whole > HOT * body(whole)).astype(np.uint8)
            self.keep = (cv2.dilate(over, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * ROUND + 1,) * 2)) == 0).astype(np.float32)
        self.share = np.maximum(grid.mean(self.keep), 1e-3)
        mean = self.mean
        shared, own = np.zeros((n - 1, *grid.shape), np.float32), np.zeros((n, *grid.shape), np.float32)
        self.first, self.second, hot = np.zeros(w.shape, np.float32), np.zeros(w.shape, np.float32), np.zeros((2, *grid.shape), np.float32)
        best, last = np.full(grid.shape, -np.inf, np.float32), None
        for k in range(n):
            green = green_of(w, k)
            now = self.bend(green).astype(np.float32), grid.mean((green > self.white).astype(np.float32) * self.keep)
            now = *now, _band(now[0])
            own[k] = mean(now[2] ** 2)
            if last is not None:
                e = shared[k - 1] = mean(now[2] * last[2])
                better = e > best
                best[better] = e[better]
                here = grid.spread(better)
                for q, (to, v) in enumerate(((self.first, last), (self.second, now))):
                    np.copyto(to[grid.on], v[0][grid.on], where=here)
                    hot[q][better] = v[1][better]
            last = now
        self.pair = q = shared.argmax(0)
        i, j = np.indices(q.shape)
        self.alike = best / np.sqrt(np.maximum(own[q, i, j] * own[q + 1, i, j], 1e-12))
        side = lambda d: np.where((q + d >= 0) & (q + d < n - 1), shared[np.clip(q + d, 0, n - 2), i, j], 0) / np.maximum(best, 1e-9)
        real = (best > 9 * _white() ** 2) & (self.alike > SAME) & (self.share > LEFT)
        self.passing = real & (np.maximum(side(-LOOSE), side(LOOSE)) >= NEAR)       # light that passes, blurred: no drawing
        self.real, self.clipped = real & ~self.passing, hot.max(0) > 0
        self.beside = (side(-1) + side(1)) / 2                                      # how much of it the pairs on either side share
        self.bands = bands(self.first), bands(self.second)
        self.both = {n: mean(a * b) for (n, a), b in zip(self.bands[0].items(), self.bands[1].values())}
        power = [{n: mean(v ** 2) for n, v in b.items()} for b in self.bands]
        self.parted = np.sqrt(np.minimum(*(p["judge's"] for p in power)) / np.maximum(np.maximum(*(p["judge's"] for p in power)), 1e-12))
        self.numbers = np.array(w.numbers)

    def mean(self, a):
        return self.grid.mean(a * self.keep) / self.share

    def of(self, picture, other=None):
        """For each size, cell by cell, the power that a picture in steady light shares with the two shots. With `other`, the picture is
        held against the second shot and `other` against the first: that is how the controls are read, free of the shots' own grain."""
        P = bands(picture)
        Q = P if other is None else bands(other)
        A, B = self.bands
        return {n: self.mean(P[n] * B[n] + Q[n] * A[n]) / 2 for n in SIZES}

    def figures(self, mine, use):
        """{size: (at the middle cell, all cells together)}"""
        if use.sum() < 1:
            return dict.fromkeys(SIZES, (np.nan, np.nan))
        return {n: (float(np.median(mine[n][use] / np.maximum(self.both[n][use], 1e-9))), float(mine[n][use].sum() / max(self.both[n][use].sum(), 1e-9)))
                for n in SIZES}

    def waves(self, use):
        """For each size, the wave in px over which half of what it weighed lies: from the drawing that the shots share in these cells."""
        c = self.grid.c
        y, x = np.argwhere(use).T if use.any() else (np.zeros(0, int),) * 2
        pick = np.random.default_rng(1).permutation(len(y))[:2000]
        window = np.outer(*[np.hanning(c + 1)[:-1]] * 2)
        cut = lambda a: a[self.grid.on].reshape(self.grid.shape[0], c, self.grid.shape[1], c).swapaxes(1, 2)[y[pick], x[pick]]
        if not len(pick):
            return dict.fromkeys(SIZES, np.nan)
        a, b = (np.fft.fft2((v - v.mean((1, 2), keepdims=True)) * window) for v in map(cut, (self.first, self.second)))
        cross = (a * b.conj()).real
        cross = np.maximum((cross / np.maximum(cross.sum((1, 2), keepdims=True), 1e-9)).mean(0), 0)
        f = np.hypot(np.fft.fftfreq(c)[:, None], np.fft.fftfreq(c)[None])
        out, order = {}, np.argsort(f.ravel())
        for n, (lo, hi) in SIZES.items():
            p = cross * (np.exp(-2 * (np.pi * lo * f) ** 2) - np.exp(-2 * (np.pi * hi * f) ** 2)) ** 2
            s = np.cumsum(p.ravel()[order])
            out[n] = float(1 / max(f.ravel()[order][np.searchsorted(s, s[-1] / 2)], 1e-6)) if s[-1] > 0 else np.nan
        return out


def green_dn(numbers):
    """What leads a master's or a finished place's light to the camera's green, exactly, by the numbers of the whole picture: the camera's
    colours were scaled so that white is 1 in each, and led to sRGB by a matrix whose rows make white of white."""
    if not numbers or not numbers.get('matrix') or not numbers.get('gains'):
        return None
    xyz = np.array([[.4124564, .3575761, .1804375], [.2126729, .7151522, .0721750], [.0193339, .1191920, .9503041]])
    to = np.array(numbers['matrix'][0], float) @ xyz
    return to[1] / to[1].sum() / numbers['gains'][1]


class _Taken:
    """A picture as the measure takes it: `green`, sensor steps in the camera's green over the place; `whole`, whether it is a whole
    render's, true up to a cut edge; `said`, what it is and how its colours were led back."""

    def __init__(self, w, what, name):
        from . import _same_place
        from .drawing import _numbers
        self.whole, self.said = False, 'a merge'
        full = w.about.get('white', 15360.) - w.about.get('black', 512.) if hasattr(w, 'about') else 14848.
        if isinstance(what, (str, pathlib.Path)) or getattr(what, '_called', '') == 'photograph':
            self.green, self.said = self._master(w, what, full)
            self.whole = True
        elif hasattr(what, 'edge') and hasattr(what, 'merge'):                      # a finished place
            _same_place(w, what)
            row = green_dn(what._numbers_from)
            if row is None:
                raise ValueError(f'{name} is a finished place without the numbers that lead its colours back to the camera\'s: finish it with measured=')
            self.green, self.said = np.asarray(what.light, np.float32) @ (row * full).astype(np.float32), 'a finished place'
        else:
            if callable(what) or getattr(what, '_called', '') == 'picture':
                raise ValueError(f'{name} is developed: its tone is bent, and its strength would be the tone\'s. Give the merge, the finished place '
                                 'or the master')
            _same_place(w, what)
            light = np.asarray(getattr(what, 'light', what), np.float32)
            if light.shape != (*w.shape, 3):
                raise ValueError(f'{name} is {light.shape}, and the place of this window {(*w.shape, 3)}')
            self.green = light[..., 1]
        if self.green.shape != w.shape:
            raise ValueError(f'{name} is {self.green.shape}, and the place of this window {w.shape}')
        self.green = _numbers(w, np.ascontiguousarray(self.green, np.float32), name)

    @staticmethod
    def _master(w, what, full):
        import types
        from . import photograph as ph
        from .judge import _matrix, _photograph
        S = what if getattr(what, '_called', '') == 'photograph' else _photograph(what)
        fit = np.linalg.inv(_matrix([w], types.SimpleNamespace(base=types.SimpleNamespace(S=S), masters=(S,))).astype(float))[:, 1]
        file = w.folder / 'finish.json'
        row, how = green_dn(json.loads(file.read_text('utf-8'))) if file.is_file() else None, 'by the numbers of the whole picture'
        if row is None or abs(fit.sum() / (row * full).sum() - 1) > .1:                 # none, or another exposure
            row, how = fit / full, 'by a fit to the window\'s own merge'
        (x, y), (h, wide) = w.where(0, 0), w.shape
        light = np.array(np.rot90(ph.opened(S.master), S.turn)[y:y + h, x:x + wide], np.float32)
        return light @ (row * full).astype(np.float32), f'a master, its colours led back {how}'


GROUPS = ('all', 'without clipped light', 'with clipped light')


class Strength:
    """How strongly pictures draw what their single shots draw, by size of detail: 1 as they do, under 1 weaker, over 1 more strongly.
    `middle`: {name: {size: the figure at the middle cell}}, `together`: the same of all cells together, where the strongest drawing rules.
    None stands where a control failed, and `withheld` says which: {size: why}. `apart`: {name: {'without clipped light': ..., 'with clipped
    light': ...}}, each {size: (middle, together)}. `with_rims`: the figures with the cells that hold only the rim of blurred light that
    passes, which were left out. `controls`: {what: {size: (middle, together)}}. `waves`: {size: (the wave in px that its filter weighs most, the wave
    over which half of what it weighed here lies)}. `cells`: which cells count; `clipped`: which of them hold light over the sensor's
    white; `kept`: {name: {size: a figure for each cell}}, of a withheld size too, which says nothing. `planes`: the first of the two shots of each cell, a number of the stack.
    `shots`: how the two compare: 'parted', the weaker one's drawing as a share of the stronger's at the middle cell, and 'beside', how much
    of what the two share the pairs before and behind them share. `weakest`: {name: up to eight cells, (x, y, figure, plane)}. `warnings`."""

    def __init__(self, w, pictures, cell, glints):
        kept = w.__dict__.setdefault('_measured', {})
        taken = {str(name): _Taken(w, what, str(name)) for name, what in pictures.items()}      # a wrong one is refused before the planes are read
        if ('shots', cell, glints) not in kept:
            kept['shots', cell, glints] = Shots(w, cell, glints)
        s = self._shots = kept['shots', cell, glints]
        from .drawing import EDGE
        self.cell, self.glints, self.said = cell, glints, {n: t.said for n, t in taken.items()}
        whole = all(t.whole for t in taken.values())
        near = np.ones(s.real.shape, bool) if whole else s.grid.off(EDGE)
        self.edge = 0 if whole else EDGE
        self.cells, self.clipped, rims = s.real & near, s.clipped & s.real & near, s.passing & near
        self.rims, self.planes = int(rims.sum()), s.numbers[s.pair]
        self.waves = {n: (wave_of(n), over) for n, over in s.waves(self.cells).items()}
        self.controls = self._controls(s)
        self.withheld = self._withheld()
        self.middle, self.together, self.apart, self.with_rims, self.kept, self.weakest = {}, {}, {}, {}, {}, {}
        told = lambda f: {n: None if n in self.withheld else v for n, v in f.items()}
        for name, t in taken.items():
            mine = s.of(s.bend(t.green).astype(np.float32))
            f = s.figures(mine, self.cells)
            self.middle[name], self.together[name] = (told({n: v[k] for n, v in f.items()}) for k in (0, 1))
            self.apart[name] = {g: told(s.figures(mine, use)) if use.sum() >= FEW else dict.fromkeys(SIZES)
                                for g, use in zip(GROUPS[1:], (self.cells & ~s.clipped, self.clipped))}
            self.with_rims[name] = told(s.figures(mine, self.cells | rims))
            self.kept[name] = {n: mine[n] / np.maximum(s.both[n], 1e-9) for n in SIZES}
            self.weakest[name] = self._weakest(name)
        use = self.cells
        self.shots = {'parted': float(np.median(s.parted[use])) if use.any() else np.nan, 'beside': float(np.median(s.beside[use])) if use.any() else np.nan}
        self.warnings = []
        if use.any() and self.shots['parted'] < PARTED:
            self.warnings.append(f'the two shots differ much: the weaker one draws {self.shots["parted"]:.2f} of the stronger at the middle cell, so 1 is no '
                                 'sharp shot\'s strength')
        elif use.any() and (s.parted[use] < PARTED).mean() > .1:
            self.warnings.append(f'in {(s.parted[use] < PARTED).mean():.0%} of the cells the weaker of the two shots draws under {PARTED} of the stronger')
        if use.any() and self.shots['beside'] < .85:
            self.warnings.append(f'the focus steps are coarse for this detail: the pairs beside the two shots share only {self.shots["beside"]:.2f} of what they '
                                 'share. The shots may both miss the best focus, and then the picture reads too high. Hold it against another picture of '
                                 'this place, and not against one of another stack')

    def where(self, i, j):
        """The middle of cell i, j: (x, y) in the full-size upright picture."""
        return self._shots.grid.where(i, j)

    def _controls(self, s):
        """What must read nothing, less, no more and more, on the same cells. The last four are read shot against shot, so that the shots'
        own grain plays no part; the first two as a picture is."""
        r = np.random.default_rng(3)
        grain = _blur(r.standard_normal(s.first.shape), .35)
        grain /= max(float(grain.std()), 1e-9)
        a, b = s.first, s.second
        see = lambda p, q=None: s.figures(s.of(p, q), self.cells)
        return {'flat, with the grain of a shot': see(grain), 'the mean of the two shots': see((a + b) / 2),
                f'the shots blurred by {SOFT} px': see(_blur(a, SOFT), _blur(b, SOFT)), 'the shots with as much grain again': see(a + grain, b + grain),
                f'the shots drawn {STRONG} times as strongly': see(a + (STRONG - 1) * (a - _blur(a, 12)), b + (STRONG - 1) * (b - _blur(b, 12)))}

    def _withheld(self):
        out, n = {}, int(self.cells.sum())
        if n < FEW:
            return dict.fromkeys(SIZES, f'only {n} cells hold drawing that counts')
        flat, mean, soft, grain, strong = self.controls.values()
        for size in SIZES:
            wrongs = []
            for wrong, says in ((max(map(abs, flat[size])) > NOTHING, 'flat grain reads {0:.2f} and not 0'),
                                (not max(soft[size]) < LESS, 'the blurred shots read {2:.2f}, no less than the sharp'),
                                (max(grain[size]) > 1 + MORE, 'grain that was added reads as {3:.2f}'),
                                (max(abs(v - STRONG) for v in strong[size]) > NEAR_ENOUGH, f'the shots drawn {STRONG} times as strongly read {{4:.2f}}'),
                                (max(mean[size]) > 1 + OWN, "the shots' own grain counts for drawing: their mean reads {1:.2f}")):
                if wrong:
                    far = [max(c[size], key=lambda v, at=at: abs(v - at)) for c, at in zip((flat, mean, soft, grain, strong), (0, 1, .5, 1, STRONG))]
                    wrongs.append(says.format(*far))
            if wrongs:
                out[size] = '; '.join(wrongs)
        return out

    def _weakest(self, name):
        from .drawing import _apart
        size = next((n for n in ('fine', "judge's", 'middle', 'finest') if n not in self.withheld), None)
        if size is None:
            return []
        k = self.kept[name][size]
        order = sorted(np.argwhere(self.cells), key=lambda q: k[tuple(q)])
        return [(*self.where(i, j), round(float(k[i, j]), 2), int(self.planes[i, j])) for i, j in _apart(order[:400], 1)[:8]]

    def __repr__(self):
        n, wide = int(self.cells.sum()), max([14, *map(len, self.middle)]) + 2
        row = lambda f: ''.join(f'{"withheld" if v is None or v[0] is None else f"{v[0]:.2f} ({v[1]:.2f})":>16}' for v in f)
        out = [f'How strongly each picture draws against its own single shots: 1 as they do. {n} cells of {self.cell} px hold drawing that counts'
               + (', glints left out' if not self.glints else '') + (f', {self.edge} px or more from a cut edge.' if self.edge else '.')]
        if not n:
            return out[0] + ' Nothing was measured.'
        out += ['At the middle cell, and in brackets all cells together, where the strongest drawing rules.', '',
                f'{"size of detail":<{wide}}' + ''.join(f'{s:>16}' for s in SIZES),
                f'{"  its waves, px":<{wide}}' + ''.join(f'{f"half over {b:.1f}":>16}' for _, b in self.waves.values())]
        for name in self.middle:
            out.append(f'{name:<{wide}}' + row([(self.middle[name][s], self.together[name][s]) for s in SIZES]))
            for g, few in zip(GROUPS[1:], (n - int(self.clipped.sum()), int(self.clipped.sum()))):
                if few >= FEW and few < n:
                    out.append(f'{"  " + g.split()[0] + " clipped":<{wide}}' + row([self.apart[name][g][s] for s in SIZES]))
        if self.clipped.any():
            out.append(f'Clipped: {int(self.clipped.sum())} cells hold light over the sensor\'s white, taken from the shorter exposure.')
        used = np.unique(self.planes[self.cells])
        out += ['', f'Held against two shots in each cell, neighbours among the planes {used[0]} to {used[-1]}. The weaker draws {self.shots["parted"]:.2f} of the '
                f'stronger; the pairs beside them share {self.shots["beside"]:.2f} of what they share.']
        out += [f'WARNING: {t}.' for t in self.warnings]
        out += [f'{self.rims} more cells hold the rim of blurred light that passes, and were left out: .with_rims has the figures with them.'] * bool(self.rims)
        out.append('Controls on these cells: ' + '; '.join(f'{what} {" ".join(f"{v[0]:.2f}" for v in c.values())}' for what, c in self.controls.items()) + '.')
        out += [f'WITHHELD, {s}: {why}.' for s, why in self.withheld.items()]
        out += [f'Weakest in {name}: ' + '; '.join(f'{x}, {y} ({k:.2f}, plane {p})' for x, y, k, p in v[:4]) + '.' for name, v in self.weakest.items() if v]
        return '\n'.join(out)
