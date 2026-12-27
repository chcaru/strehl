"""price: what one merge costs against another, each cost apart: ground, new light, light gone, glints and their rims.

The models are the review of the lost drawing (experiments/quality-fixes-2026-12-18, reviews, `cost.py` and `ground8.py`) and that
lane's `ground.py` and `rims.py`. A balance hides that a new fault comes where an old one goes, so new and gone are never summed."""
import pathlib

import cv2
import numpy as np

from . import _same_place
from .detail import save_png
from .drawing import CELL, Drawing, _apart, _blur, _drawn, _in_cells, _mean, _numbers, _off_the_cut, _under, _white
from .help import call
from .rule import marks_of_light

SMOOTH = 4.0                    # pixels: the blur under which smooth light is judged
OVER, UNDER, STEP = 1.25, .75, 10.0         # over the greatest of the near planes, under their least, and so many DN more
PART = .15                      # of a cell's pixels: with so many it counts
BEFORE, BEHIND = 4, 5           # planes round the first of the sharpest two that are near
DARK, PIECE, OFF = 16.0, 2000, 256          # ground: under so many DN when blurred by 6 px, in a piece of so many pixels, so far from a cut
DRAWN = .7                      # and whose planes share less than so many times the noise there
LINE = .1                       # DN: what the ground may gain
RINGS = (0, 8, 16, 32, 64, 1e9)
PEAK, AROUND, CORE, RIM = 12, 8, 3, 16      # glints: the greatest within so many px, over so many times what lies round it; its rim
DIM, RIMS = .1, 3.0             # a glint's top lower by this share; a rim wider by so many per cent of the light there


def _merge_of(a, which):
    """The merge in something that `fold`, `replay` or `finish` gave, or an array."""
    if hasattr(a, 'edge') and hasattr(a, 'merge'):                      # a finished place
        if a.merge is None:
            raise ValueError(f'{which} is a finished place that was made from a merge of your own, and does not hold it: give the '
                             'two merges first, and the finished places as finished=(before, after)')
        a = a.merge
    return np.asarray(getattr(a, 'light', a), np.float32)


class _Near:
    """The greatest and the least light of the planes near the sharp two of each cell: smooth in three colours, bare in green."""

    def __init__(self, w, c):
        d = _drawn(w, c)
        ny, nx = d.pair.shape
        self.high = np.full((ny * c, nx * c, 3), -np.inf, np.float32)
        self.low, self.top, self.floor = -self.high, self.high[..., 1].copy(), -self.high[..., 1]
        for k in range(len(w.numbers)):
            near = d.strong & (k >= d.pair - BEFORE) & (k <= d.pair + BEHIND)
            if not near.any():
                continue
            here, light = near.repeat(c, 0).repeat(c, 1), w.planes[k]
            for q in range(3):
                v = _blur(light[..., q], SMOOTH)[:ny * c, :nx * c]
                np.maximum(self.high[..., q], v, out=self.high[..., q], where=here)
                np.minimum(self.low[..., q], v, out=self.low[..., q], where=here)
            v = light[:ny * c, :nx * c, 1]
            np.maximum(self.top, v, out=self.top, where=here)
            np.minimum(self.floor, v, out=self.floor, where=here)


def _near(w, c):
    kept = w.__dict__.setdefault('_measured', {})
    if ('near', c) not in kept:
        kept['near', c] = _Near(w, c)
    return kept['near', c]


class Price:
    """What a merge, `after`, costs against another, `before`. Masks of cells of `cell` pixels, of those in `judged`: `new_light`,
    smooth light over every plane near the sharp one that `before` had not; `light_gone`, such light that `before` had; `new_dark`,
    smooth light under every near plane that `before` had not; `dark_gone`; `more_light`, `more_dark`, cells that had it before and have
    more of it now, by a quarter and 10 DN; `unknown`, cells where no plane is sharp and the smooth
    light changed as much, up or down. `sees`: the share of the judged cells in which a veil put in on purpose is found.
    `ground`: a dict, or None where there is no black ground: its pixels, its light, the change of each colour in the worst ring from
    its edge, and after Develop where a photograph was given. `glints`: a list of dicts, one a glint: x, y, before, after, plane
    (tops, DN), bright, dark (how much wider its rims are, in % of the light there; None where no plane is sharp round it).
    `dimmed` those over a tenth lower. `drawing`: (lost before, back, newly lost) in cells. `worst`: {what: [(x, y, how much), ...]}.
    `marks`: {'before': words, 'after': words}, what was done to the light of each, by a rule or a layer, and what that owes.
    `map`: the merge in grey with green on new or more light, red on new or more dark, blue on light and dark that went, amber where nobody knows."""

    def __init__(self, w, before, after, S, finished, ground, cell):
        _same_place(w, before), _same_place(w, after)
        a, b = _merge_of(before, 'before'), _merge_of(after, 'after')
        for v, which in ((a, 'before'), (b, 'after')):
            if v.shape != (*w.shape, 3):
                raise ValueError(f'{which} is {v.shape}, and the place of this window {(*w.shape, 3)}')
            _numbers(w, v, which)
        if finished is None and all(hasattr(v, 'edge') and callable(v) for v in (before, after)):
            finished = before, after
        self.cell, self._w, self._corner, self._light = cell, w, w.where(0, 0), b[..., 1]
        one, two = Drawing(w, a, cell), Drawing(w, b, cell)
        self.drawing = two.back(one)
        d = _drawn(w, cell)
        self.judged = d.strong & d.inside
        self.plane = one.plane
        self.worst, self.marks = {}, {}
        for name, v in (('before', before), ('after', after)):      # a merge by a rule, or a place that was finished from one
            its = getattr(v, 'marks', None) or (marks_of_light(v, True) if getattr(v, 'rule', None) else [])
            self.marks[name] = 'its light: ' + ', '.join(its) if its else ''
        self._smooth(a, b, d, _near(w, cell))
        self._glints(a[..., 1], b[..., 1], _near(w, cell))
        self.ground = self._ground(a, b, d, ground)
        self.developed = None
        if S is not None:
            if finished is None:
                raise ValueError('with a photograph, S=, the finished places are wanted too: give what finish(w, ...) gave as before '
                                 'and after, or as finished=(before, after)')
            self._develop(S, finished)

    def where(self, i, j):
        """The middle of cell i, j: (x, y) in the full-size upright picture."""
        return tuple(int(c + n * self.cell + self.cell // 2) for c, n in zip(self._corner, (j, i)))

    def _name(self, what, which, much):
        order = sorted(np.argwhere(which), key=lambda q: -abs(much[tuple(q)]))
        found = [(*self.where(i, j), round(float(much[i, j]), 1)) for i, j in _apart(order, 1)[:8]]
        if found:
            self.worst[what] = found

    def _smooth(self, a, b, d, near):
        c = self.cell
        ny, nx = d.pair.shape
        outside, change = {}, None
        veil = np.zeros((c, c), bool)
        veil[c // 4:c - c // 4, c // 4:c - c // 4] = True
        for name, v in (('before', a), ('after', b), ('veiled', None)):
            over, under = np.zeros((ny * c, nx * c), bool), np.zeros((ny * c, nx * c), bool)
            much = [np.zeros((ny, nx), np.float32) for _ in range(2)]                  # how far over, how far under, the mean of a cell
            for q in range(3):
                smooth = _blur((a if v is None else v)[..., q], SMOOTH)[:ny * c, :nx * c]
                if v is None:
                    smooth = np.where(np.tile(veil, (ny, nx)), smooth * 1.5 + 20, smooth)
                high, low = near.high[..., q], near.low[..., q]
                with np.errstate(invalid='ignore'):
                    over |= smooth > high * OVER + STEP
                    under |= smooth < low * UNDER - STEP
                    out = [_mean(np.where(np.isfinite(high), np.maximum(d, 0), 0), c) for d in (smooth - high, low - smooth)]
                much = [np.maximum(m, v) for m, v in zip(much, out)]
            outside[name] = _mean(over, c) > PART, _mean(under, c) > PART, much[0], -much[1]
        (o, u, wide, deep), (O, U, high, low) = outside['before'], outside['after']
        self.new_light, self.light_gone = self.judged & O & ~o, self.judged & o & ~O
        self.new_dark, self.dark_gone = self.judged & U & ~u, self.judged & u & ~U
        self.sees = float(outside['veiled'][0][self.judged].mean()) if self.judged.any() else float('nan')
        # Where no plane is sharp nobody can say which of the two is right. That it changed can be said.
        rose, step = np.zeros((ny * c, nx * c), bool), np.zeros((ny, nx), np.float32)
        fell, up, down = rose.copy(), step.copy(), step.copy()
        for q in range(3):
            p, r = (_blur(v[..., q], SMOOTH)[:ny * c, :nx * c] for v in (a, b))
            rose |= r > p * OVER + STEP
            fell |= r < p * UNDER - STEP
            change = _mean(r - p, c)
            up, down = np.maximum(up, change), np.minimum(down, change)
            step = np.where(np.abs(change) > np.abs(step), change, step)
        self.unknown = d.inside & ~d.strong & (_mean(rose | fell, c) > PART)
        # A veil that was there and grows is not new, and is a cost all the same.
        self.more_light, self.more_dark = self.judged & o & O & (_mean(rose, c) > PART), self.judged & u & U & (_mean(fell, c) > PART)
        self._name('new light', self.new_light, high)
        self._name('more light', self.more_light, up)
        self._name('light gone', self.light_gone, wide)
        self._name('new dark', self.new_dark, low)
        self._name('more dark', self.more_dark, down)
        self._name('dark gone', self.dark_gone, deep)
        self._name('changed where no plane is sharp', self.unknown, step)

    def _glints(self, a, b, near):
        inside = np.zeros(a.shape, bool)
        full = self._inside_px()
        inside[:full.shape[0], :full.shape[1]] = full
        for edge in (inside[:2 * RIM], inside[-2 * RIM:], inside[:, :2 * RIM], inside[:, -2 * RIM:]):
            edge[:] = False
        one, two = _blur(a, 1), _blur(b, 1)
        both = np.maximum(one, two)
        # The middle light of the 68 px round each pixel. The filter takes 8 bits: the root of the light, doubled, fits them.
        root = np.clip(2 * np.sqrt(np.maximum(both[::4, ::4], 0)), 0, 255).astype(np.uint8)
        around = cv2.medianBlur(np.ascontiguousarray(root), 17).astype(np.float32) ** 2 / 4
        around = around.repeat(4, 0).repeat(4, 1)[:a.shape[0], :a.shape[1]]
        tops = inside & (both >= cv2.dilate(both, np.ones((2 * PEAK + 1,) * 2, np.uint8))) & (both > AROUND * np.maximum(around, 20))
        self.glints = []
        for i, j in np.argwhere(tops):
            cut = np.s_[i - 2 * RIM:i + 2 * RIM, j - 2 * RIM:j + 2 * RIM]
            at = np.s_[i - 3:i + 4, j - 3:j + 4]
            g = {'x': int(self._corner[0] + j), 'y': int(self._corner[1] + i), 'before': float(one[at].max()), 'after': float(two[at].max()),
                 'plane': None, 'bright': None, 'dark': None}
            if i + 2 * RIM <= near.top.shape[0] and j + 2 * RIM <= near.top.shape[1]:
                high, low = near.top[cut], near.floor[cut]
                known = np.isfinite(high)
                core = high > .5 * high[2 * RIM - 3:2 * RIM + 4, 2 * RIM - 3:2 * RIM + 4].max()
                far = cv2.distanceTransform((~core).astype(np.uint8), cv2.DIST_L2, 5)
                y, x = np.indices(core.shape) - 2 * RIM
                ring = known & (far > CORE) & (np.hypot(x, y) <= RIM + CORE)
                if known[at[0].start - cut[0].start:at[0].stop - cut[0].start, at[1].start - cut[1].start:at[1].stop - cut[1].start].all():
                    g['plane'] = float(high[2 * RIM - 3:2 * RIM + 4, 2 * RIM - 3:2 * RIM + 4].max())
                if ring.sum() >= 100:
                    base = max(float((high[ring] + low[ring]).mean() / 2), 1)
                    wide = [[100 * float(np.maximum(s, 0).mean()) / base for s in (v[cut][ring] - high[ring], low[ring] - v[cut][ring])] for v in (a, b)]
                    g['bright'], g['dark'] = (wide[1][k] - wide[0][k] for k in (0, 1))
            self.glints.append(g)
        self.dimmed = [g for g in self.glints if g['after'] < (1 - DIM) * g['before']]
        self.brighter = [g for g in self.glints if g['after'] > (1 + DIM) * g['before']]
        named = lambda which, much: sorted(((g['x'], g['y'], round(much(g), 1)) for g in which), key=lambda v: -abs(v[2]))[:8]
        for what, which, much in (
                ('glint dimmed', self.dimmed, lambda g: 100 * (g['after'] / max(g['before'], 1e-9) - 1)),
                ('bright rim', [g for g in self.glints if (g['bright'] or 0) > RIMS], lambda g: g['bright']),
                ('dark rim', [g for g in self.glints if (g['dark'] or 0) > RIMS], lambda g: g['dark'])):
            if which:
                self.worst[what] = named(which, much)

    def _inside_px(self):
        return _off_the_cut(self._w, self.cell).repeat(self.cell, 0).repeat(self.cell, 1)

    def _ground(self, a, b, d, given):
        """The bare black ground: the darkest flat light, with no drawing in it."""
        w, c = self._w, self.cell
        if given is not None:
            g = np.asarray(given) > .5
            if g.shape != w.shape:
                raise ValueError(f'ground= is a mask over the window\'s place, {w.shape}, and not {g.shape}')
        else:
            g = (_blur(a[..., 1], 6) < DARK) & self._off(w)
            # Dark skin with drawing in it is no ground. Its dark pixels alone are asked, or no cell at the animal's edge had any.
            much = _in_cells(g * d.first * d.second / d.noise, c).sum(-1) / np.maximum(_in_cells(g, c).sum(-1), 1)
            drawn = (much > (DRAWN * _white()) ** 2).repeat(c, 0).repeat(c, 1)
            g[:drawn.shape[0], :drawn.shape[1]] &= ~drawn
            _, lab, sizes, _ = cv2.connectedComponentsWithStats(g.astype(np.uint8), connectivity=4)
            big = sizes[:, cv2.CC_STAT_AREA] >= PIECE
            big[0] = False
            g = big[lab]
        self._black = g
        if not g.any():
            return None
        far = cv2.distanceTransform(np.pad(g, 1, 'edge').astype(np.uint8), cv2.DIST_L2, 5)[1:-1, 1:-1]
        rings = []
        for lo, hi in zip(RINGS, RINGS[1:]):
            ring = g & (far > lo) & (far <= hi)
            if ring.sum() > 300 or not rings and hi == RINGS[-1]:
                rings.append(((b[ring] - a[ring]).mean(0), lo, hi))
        rings = rings or [((b[g] - a[g]).mean(0), 0, RINGS[-1])]
        change, lo, hi = max(rings, key=lambda r: r[0].max())           # the ring that gained most; if none did, that changed most
        if change.max() <= LINE:
            change, lo, hi = max(rings, key=lambda r: np.abs(r[0]).max())
        i, j = np.unravel_index(far.argmax(), far.shape)
        out = {'pixels': int(g.sum()), 'at': (int(self._corner[0] + j), int(self._corner[1] + i)), 'light': a[g].mean(0).round(2).tolist(),
               'change': change.round(3).tolist(), 'ring': (lo, None if hi == RINGS[-1] else hi), 'most': round(float(change.max()), 3)}
        if out['most'] > LINE:
            self.worst['ground'] = [(*out['at'], out['most'])]
        return out

    @staticmethod
    def _off(w):
        """Pixels that lie OFF or more from a cut edge."""
        from . import _upright
        h, wide = w.shape
        x0, y0 = w.where(0, 0)
        left, top, kw, kh = _upright(w._rect, w._size, w.turn)
        W, H = w._size[::-1] if w.turn % 2 else w._size
        x, y = x0 + np.arange(wide), y0 + np.arange(h)
        fits = lambda v, a, b, end: ((a <= 0) | (v - a >= OFF)) & ((b >= end) | (b - v > OFF))
        return fits(y, top, top + kh, H)[:, None] & fits(x, left, left + kw, W)[None]

    def _develop(self, S, finished):
        """What of it shows: 8 bits after Develop, as they are and 2 stops brighter."""
        from .look import _shown, _side
        from .sheet import its_light
        h, wide = self._w.shape
        rect = (*self._corner, wide, h)
        seen = []
        for f in finished:
            side = _side(f, {}, False)
            if side.picture is None or side.picture.S is not S:
                raise ValueError('finished= takes what finish(w, ...) gave, and S the photograph that was opened last')
            codes = side.picture.crop(rect)
            if codes.shape[:2] != (h, wide):
                raise ValueError(f'the photograph has no {wide} x {h} pixels at {self._corner}: is S the same picture, upright?')
            name = ('before', 'after')[len(seen)]
            its = its_light(side.picture, hasattr(f, '_at'))
            self.marks[name] = '; '.join(w for w in (self.marks[name], its and f'as developed, {its}') if w)
            seen.append([_shown(codes, side, stops, None, (0, 1)).astype(np.int16) for stops in (0, 2)])
        self.developed = {}
        for k, stops in enumerate((0, 2)):
            p, q = (s[k] for s in seen)
            moved = np.abs(q - p).max(2)
            out = {'changed': float((moved > 2).mean())}
            if self._black.any():
                g = self._black
                i, j = np.unravel_index(np.where(g, moved, -1).argmax(), g.shape)
                out |= {'ground most at': (int(self._corner[0] + j), int(self._corner[1] + i))}
                out |= {'ground before': float(p[g].mean()), 'ground after': float(q[g].mean()), 'ground most': int(moved[g].max()),
                        'ground changed': float((moved[g] > 2).mean())}
            self.developed[stops] = out

    @property
    def map(self):
        """The merge `after` in grey with its cells marked, [i, j, red green blue], 0 to 1."""
        return _under(self._light, self.cell, {(1, .7, .1): self.unknown, (.1, .35, 1): self.light_gone | self.dark_gone,
                                               (.1, 1, .2): self.new_light | self.more_light, (1, .1, .1): self.new_dark | self.more_dark})

    def save(self, file):
        """Draw the map as a PNG under a new name."""
        return save_png((self.map * 255 + .5).astype(np.uint8), pathlib.Path(file))

    def __repr__(self):
        lost, back, newly = self.drawing
        out = [f'Drawing: {lost} cells lost before, {back} of them back, {newly} newly lost.']
        g = self.ground
        if g is None:
            out.append('Black ground: none found in this place; ground= takes a mask.')
        else:
            lo, hi = g['ring']
            ring = f'{lo:g} to {hi:g} px from its edge' if hi else f'over {lo:g} px from its edge' if lo else 'all of it'
            out.append(f'Black ground, {g["pixels"]} px round {g["at"][0]}, {g["at"][1]}, {g["light"][1]:.1f} DN in green: '
                       f'red {g["change"][0]:+.2f}, green {g["change"][1]:+.2f}, blue {g["change"][2]:+.2f} DN where it changes most, {ring}. '
                       + (f'OVER the line of {LINE:g} DN.' if g['most'] > LINE else f'Within the line of {LINE:g} DN.'))
        for stops, d in (self.developed or {}).items():
            says = 'After Develop' if not stops else 'And 2 stops brighter'
            out.append((f'  {says}: the ground {d["ground before"]:.2f} to {d["ground after"]:.2f} of 255, {100 * d["ground changed"]:.2f} % of it '
                        f'by over 2, the most, {d["ground most"]}, at {d["ground most at"][0]}, {d["ground most at"][1]}; ' if 'ground most' in d else f'  {says}: ')
                       + f'{100 * d["changed"]:.2f} % of the whole place changed by over 2 of 255.')
        out += [f'Of what was given as {name}: {words}.' for name, words in self.marks.items() if words]
        if self.developed is None:
            out.append('  Whether it shows after Develop was not asked: give S= and finished places.')
        n = int(self.judged.sum())
        if not n:
            out.append('Smooth light: in no cell is a plane sharp, 500 px or more from a cut edge: nothing was judged.')
        else:
            out.append(f'Smooth light, {n} cells: NEW light that no near plane has in {self.new_light.sum()}, such light gone from '
                       f'{self.light_gone.sum()}; NEW dark under every near plane in {self.new_dark.sum()}, gone from {self.dark_gone.sum()}. '
                       f'A veil put in on purpose is seen in {100 * self.sees:.0f} %.')
            if self.more_light.any() or self.more_dark.any():
                out.append(f'  Of what was there before, light over every near plane grew in {self.more_light.sum()} cells, dark under them all in '
                           f'{self.more_dark.sum()}.')
        if self.unknown.any():
            out.append(f'  In {self.unknown.sum()} more cells no plane is sharp, and the smooth light changed by over a quarter: look.')
        rims = [r for r in self.glints if r['bright'] is not None]
        if self.glints:
            out.append(f'Glints, {len(self.glints)}: {len(self.dimmed)} have a top over a tenth lower, {len(self.brighter)} over a tenth '
                       f'higher. Rims round {len(rims)}: {sum(r["bright"] > RIMS for r in rims)} got a wider bright one, '
                       f'{sum(r["dark"] > RIMS for r in rims)} a wider dark one.')
        else:
            out.append('Glints: none found.')
        if self.worst:
            unit = {'glint dimmed': ' %', 'bright rim': ' %', 'dark rim': ' %'}
            out.append('Look at:')
            out += [f'  {what}: ' + '; '.join(f'{x}, {y} ({v:+.1f}{unit.get(what, " DN")})' for x, y, v in at[:5])
                    for what, at in self.worst.items()]
        return '\n'.join(out)


@call
def price(w, before, after, *, S=None, finished=None, ground=None, cell=CELL):
    """Says what one merge costs against another: ground, veils, holes, glints, each apart.

    When: My cure brings the hairs back. What does it spoil elsewhere: is the ground still black, are there new veils,
        are the glints whole?
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: Beside the calls
    Asked as: price of a cure, what does it cost, side effects, what got worse, compare two merges, two folds, before and
        after, black ground lifted, is the ground still black, new veil, new smooth light, glints dimmed, rim, halo round
        a glint, harm, regression
    Arguments:
        w (a window): what `window` gave.
        before (a merge): what `fold` or `replay` gave, an array over the window's place in sensor steps and in the
            camera's own colours, which a master's light is not (judge takes two masters), or what `finish` gave: that holds the merge it was made from.
        after (a merge): the other one.
        S (a photograph): what stack(...) opened, of the same picture. Then the two finished places are developed as
            this photograph is, and the ground is told in steps of 255 too, as it stands and 2 stops brighter.
        finished (two finished places): what finish(...) gave for before and for after, where these two are merges.
        ground (a mask over the place): where the bare ground is, if you know. Without it, it is looked for.
        cell (pixels): the side of a cell.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['mirror'], size=400, store=m.store)
        a = fold(w)
        spoilt = a.light.copy()
        spoilt[160:240, 40:120] += 300                   # a veil, laid in on purpose
        p = price(w, a, spoilt)
        print(p)
        p.map
    Gives: lines to read, each cost apart, and at last the places to look at. New and gone are never summed: a balance
        hides that a fault comes where another goes. Where one is a merge by a rule, or was developed with a layer that was
        drawn or mixed, a line says so: .marks.
        Black ground: the darkest flat light, under 16 DN, in pieces of 2,000 px or more, where nothing is drawn; its
        change in rings from its edge, the worst ring told. The line is 0.1 DN more light in any colour, a choice.
        Smooth light: blurred by 4 px, in cells where a plane is sharp, held against the ten planes round it. New light is
        over the greatest of them by a quarter and 10 DN, new dark as far under the least, in 15 % of a cell. Each time
        a veil is laid in on purpose, and the line says in how many cells it is seen.
        Glints: tops over 8 times the light round them, in either of the two. A rim is light over the brightest, or under
        the darkest, of the ten planes, 3 to 19 px off the glint; it is wider if it grew by 3 % of the light there.
        Where such light or dark stood before and grew by more than a quarter and 10 DN, a line of its own says so.
        .new_light, .light_gone, .more_light, .new_dark, .dark_gone, .more_dark and .unknown are cells, .ground, .developed, .glints, .drawing and
        .worst the rest: help(p). .map and .save(file) draw it: green new or more light, red new or more dark, blue what went, amber
        changed where no plane is sharp.
    Costs: every plane is read twice at the first asking of a window, once if drawing(w, ...) was asked before; then
        seconds for each pair. With S= Strehl's Develop runs once for each of the two.
    Cannot: say which of two pictures is better: look at the places. Say what a cure costs in grain, which is the price of
        fewer planes: noise_in and texture do. Compare two merges whose planes were laid otherwise: a shift of one pixel reads
        as rims, dark and a lifted ground everywhere. Judge where no plane is sharp, such as plain skin: there
        it says only that the light changed. Take small dark skin for skin: what is as dark and flat as ground counts as
        ground, so look at the place it names or give ground=. See a rim at an edge that is no glint. See a veil that is
        blurred in one of the ten planes themselves. Cells within 500 px of a cut edge, and ground within 256, are
        not judged. "2 stops brighter" lightens the developed picture, as look(stops=2) does; it is not
        Develop's own exposure.
    Near: drawing, judge, fold, finish, foreign, seam, look
    """
    return Price(w, before, after, S, finished, ground, int(cell))
