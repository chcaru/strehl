"""Four measures of a merge beside the planes that it was made from: texture, foreign, noise_in and seam.

Each was written, in another form, by the reviewer of a cure who wanted to be fooled least; the page of each
names an input that fools it all the same, and test-bench-measure.py holds that input. None of them says
that a picture is good."""
import numpy as np

from . import _same_place
from .help import call

CELL, PAIR_CELL = 24, 48        # pixels: a cell of `texture`, a cell of `foreign`
REACH = 8                       # planes to each side of the sharp one whose light is at home in a cell
OVER, LEAST = 1.2, 3.0          # foreign: over the brightest of those by so much, and by so many DN
ARC, SIDE = 16, 3               # seam: the length of a piece of the edge, and how far from it is looked, pixels


def _green(a, what='this'):
    if a.ndim != 3:
        raise ValueError(f'{what} has one colour a pixel, as a stack of single shots gives: these measures need three')
    return np.ascontiguousarray(a[..., 1], np.float32)


def blur(v, sigma):
    """A round Gaussian over a picture, in single precision; the edge goes on past the edge."""
    r = int(4 * sigma + 0.5)
    k = np.exp(-0.5 * (np.arange(-r, r + 1) / sigma) ** 2)
    k = (k / k.sum()).astype(np.float32)
    for axis in (0, 1):
        n = v.shape[axis]
        p = np.pad(v, [(r, r) if q == axis else (0, 0) for q in (0, 1)], 'edge')
        cut = [slice(None)] * 2
        cut[axis] = slice(r, r + n)
        out = k[r] * p[tuple(cut)]
        for d in range(1, r + 1):                       # the two at the same distance together
            a, b = list(cut), list(cut)
            a[axis], b[axis] = slice(r - d, r - d + n), slice(r + d, r + d + n)
            out += k[r + d] * (p[tuple(a)] + p[tuple(b)])
        v = out
    return v


def _fine(v):
    """Detail of about 2 to 8 pixels."""
    return (blur(v, .8) - blur(v, 3)).astype(np.float32)


def _cells(v, c):
    h, w = (n // c for n in v.shape)
    return v[:h * c, :w * c].reshape(h, c, w, c).mean((1, 3), dtype=np.float64)


def _spread_out(m, c, shape):
    """A number a cell, over the pixels; the last row and column go on to the edge."""
    i, j = (np.minimum(np.arange(n) // c, k - 1) for n, k in zip(shape, m.shape))
    return m[np.ix_(i, j)]


def _together(a, b, c):
    return _cells(a * b, c) - _cells(a, c) * _cells(b, c)


class _Picks:
    """What the planes say of each cell: the light, the fine detail, and what two planes that follow each
    other share."""

    def __init__(self, w, c):
        from .replay import _in_order
        if min(w.shape) < c:
            raise ValueError(f'the place is smaller than a cell of {c} pixels')
        n, shape = len(w.planes), tuple(q // c for q in w.shape)
        self.light, self.power, self.common = (np.zeros((n, *shape), np.float32) for _ in range(3))
        last = [None]

        def work(k):
            v = _green(w.planes[k], 'the window')
            return _cells(v, c), _fine(v)

        def take(k, found):
            self.light[k], f = found
            self.power[k] = _together(f, f, c)
            if k:
                self.common[k - 1] = _together(f, last[0], c)
            last[0] = f
        _in_order(work, n, take)
        self.n, (self.i, self.j) = n, np.indices(shape)

    def dim(self):
        """The sharp plane among those that are dim there: a blurred glint brings detail, and light with it."""
        light = np.maximum(self.light, 1) ** 2
        k = np.where(self.light <= 1.5 * self.light.min(0), self.common / light, -1)[:-1].argmax(0)
        up = self.power[k + 1, self.i, self.j] / light[k + 1, self.i, self.j]
        return np.where(up > self.power[k, self.i, self.j] / light[k, self.i, self.j], k + 1, k)

    def strong(self):
        """The first of the two neighbours that share the most fine detail, whatever their light."""
        return self.common[:-1].argmax(0)

    def shared(self, k):
        """How alike planes k and k + 1 are there: 1 the same detail, 0 noise."""
        k = np.minimum(k, self.n - 2)
        a, b = (self.power[q, self.i, self.j] for q in (k, k + 1))
        return self.common[k, self.i, self.j] / np.sqrt(np.maximum(a * b, 1e-12))


def _picks(w, c):
    kept = w.__dict__.setdefault('_measured', {})
    if c not in kept:
        kept[c] = _Picks(w, c)
    return kept[c]


def _with_its_neighbours(k):
    """Where half or more of the cells round a cell name a plane within 5 of its own."""
    p = np.pad(k.astype(np.float32), 1, constant_values=np.nan)
    h, w = k.shape
    round_it = np.array([p[1 + a:1 + a + h, 1 + b:1 + b + w] for a in (-1, 0, 1) for b in (-1, 0, 1) if a or b])
    return (np.abs(round_it - k) <= 5).sum(0) * 2 >= np.isfinite(round_it).sum(0)


def _light_of(w, a):
    _same_place(w, a)
    light = getattr(a, 'light', a)
    if np.shape(light)[:2] != w.shape:
        raise ValueError(f'the picture is {np.shape(light)}, and the place of this window {w.shape}')
    return _green(np.asarray(light), 'the picture')


def _sharp(w, k, cell, plane):
    """The fine detail of the plane that each cell is held against, laid together."""
    from .replay import _in_order
    kept = w.__dict__.setdefault('_measured', {})
    if ('ref', cell, plane) not in kept:
        ref, own, used = np.zeros(w.shape, np.float32), _spread_out(k, cell, w.shape), np.unique(k)

        def take(n, fine):
            here = own == used[n]
            ref[here] = fine[here]
        _in_order(lambda n: _fine(_green(w.planes[used[n]], 'the window')), len(used), take)
        kept['ref', cell, plane] = ref
    return kept['ref', cell, plane]


def _chosen(w, cell):
    """For each cell the plane that is sharp there, whether it was found in two ways that agree, and whether only the first way is sure."""
    p = _picks(w, cell)
    k = p.dim()
    fit = (p.shared(k) > .7) & (k > 1) & (k < p.n - 2) & (p.light[k, p.i, p.j] > 20)
    agree = np.abs(k - p.strong()) <= 5
    return k, fit & agree, fit & ~agree & _with_its_neighbours(k)


class Texture:
    """How a picture holds the texture of the sharp plane, a number for each cell of `cell` pixels.
    `strength` is the spread of the fine detail over that of the sharp plane, `alike` how alike the two are
    (1 the same, 0 nothing in common), `plane` the plane of the stack each cell was held against, `sure`
    where that plane was found in two ways that agree. `unsure` is where the skin is lit and has detail, and
    half of the cells round it name the same plane within 5, but the second way names another, as beside a
    bright glint. `weak` is where strength or alike is under a half, in every cell, judged or not. `where(i,
    j)` is the middle of cell i, j in the full-size upright picture."""

    def __init__(self, w, light, plane, cell):
        self.cell, self._corner = cell, w.where(0, 0)
        g = _light_of(w, light)
        shape = tuple(q // cell for q in g.shape)
        if plane is None:
            k, self.sure, self.unsure = _chosen(w, cell)
        else:
            k = np.full(shape, w.numbers.index(plane))
            self.sure, self.unsure = np.ones(shape, bool), np.zeros(shape, bool)
        self.plane = np.array(w.numbers)[k]
        f, ref = _fine(g), _sharp(w, k, cell, plane)
        mine, its = (np.maximum(_together(v, v, cell), 0) for v in (f, ref))
        self.strength = np.sqrt(mine / np.maximum(its, 1e-9))
        self.alike = _together(f, ref, cell) / np.sqrt(np.maximum(mine * its, 1e-12))
        self.weak = (self.strength < .5) | (self.alike < .5)

    def where(self, i, j):
        """The middle of cell i, j: (x, y) in the full-size upright picture."""
        return tuple(int(c + n * self.cell + self.cell // 2) for c, n in zip(self._corner, (j, i)))

    def __repr__(self):
        s = self.sure
        more = f' Weak, and the plane is not sure: {(self.weak & self.unsure).sum()} more.' if self.unsure.any() else ''
        if not s.any():
            return f'In none of {s.size} cells is the sharp plane sure: name one, plane=.{more}'
        return (f'{s.sum()} of {s.size} cells of {self.cell} px judged: strength {np.median(self.strength[s]):.2f}, alike '
                f'{np.median(self.alike[s]):.2f} at the median. {(self.weak & s).sum()} are weak, under a half in one of the '
                f'two.{more}')


@call
def texture(w, light, *, plane=None, cell=CELL):
    """Measures how much of the sharp plane's texture a picture holds, cell by cell.

    When: It looks flat, or smoother than the shots. Is the skin's own texture still there, and is it the
        same one?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: texture, detail kept, sharpness, as sharp as the plane, how much is left, flat, plastic, waxy, over-sharpened,
        where does it lose most, a list of weak places, search the whole window, compare
        with the best shot, score, measure, referee
    Arguments:
        w (a window): what `window` gave.
        light (a picture): [i, j, red green blue] over the window's place, in sensor steps, or a merge that
            holds one.
        plane (a plane of the stack): held against this one everywhere. Without it each cell gets its own.
        cell (pixels): the side of a cell. A cell that a bright edge crosses looks well textured: take cell=
            smaller than the patch.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['plain skin'], size=192, store=m.store)
        t = texture(w, w.whole)
        print(t)
        numpy.dstack([t.strength * t.sure] * 3)          # a cell of 24 px each, black where no plane was sure
    Gives: for each cell .strength, the spread of its detail of 2 to 8 px over that of the sharp plane, and
        .alike, how far it is the same detail: 1 the same, 0 nothing in common. .plane says which plane,
        .sure where two ways of finding it agree within 5 planes, and .where(i, j) where the cell is. Good
        skin has both near 1; .weak is where one of them is under a half. Cells beside a bright glint are
        mostly not sure, and flat patches lie there: look at .strength there too, or name plane=. Those
        whose plane the cells round them bear out are .unsure. Is one patch mended? The print cannot tell.
        Look at the planes, name the one that shows its skin, plane=, take cell= smaller than the patch, and
        read .strength and .alike in its cells before and after: both near 1 is mended. The print then
        speaks of the whole place: leave it. For the whole place add the two counts of weak cells, before
        and after: they say better or worse, not how much. Where all was mended that could be, they fell by
        53 to 77 %.
    Costs: every plane is read once at the first asking of a window and cell size, and the sharp ones once
        more; then seconds.
    Cannot: tell good detail from bad. Noise, or a blurred glint pasted in, raises strength: then alike
        falls. It is fooled where the automatic plane is the wrong one: a crisp glint that adds less than
        half of the skin's own light is taken for the skin's detail, and a merge that shows it gets full
        marks. On a green scarab two ways of finding the plane agreed in 56 % of the cells only. So look at
        the plane that it names, or name one yourself. A smooth veil of twice the skin's light gets full
        marks too: foreign finds it. A cell in neither count can be flat too: beside a glint, or on a steep
        slope. It judges green alone. This call moves to the shelf when a shelf tool can take a window.
    Near: foreign, noise_in, lost, along
    """
    if plane is not None and plane not in w.numbers:
        raise ValueError(f'plane {plane} is not in this window: it holds {w.numbers[0]} to {w.numbers[-1]}')
    return Texture(w, light, plane, int(cell))


class Foreign:
    """Light that no plane near the sharp one has. `over`, [i, j], is how many sensor steps (DN) the picture
    lies over the brightest of them, 0 where it does not count; `judged`, [i, j], where a sharp plane was
    found; `share` the share of the judged pixels that have such light. `plane` is the sharp plane of the
    stack for each cell of `cell` pixels."""

    def __init__(self, w, light):
        from .replay import _in_order
        c, g = PAIR_CELL, _light_of(w, light)
        self.cell = c
        p = _picks(w, c)
        k = p.strong()
        kept = w._measured
        if 'home' not in kept:
            top, pair = np.zeros(g.shape, np.float32), _spread_out(k, c, g.shape)

            def take(q, v):
                near = np.abs(pair - q) <= REACH
                top[near] = np.maximum(top[near], v[near])
            _in_order(lambda q: blur(_green(w.planes[q]), 1.5), p.n, take)
            kept['home'] = top
        sure = (p.shared(k) >= .5) & (p.light[k, p.i, p.j] > 5) & (k > 1) & (k < p.n - 3)
        self.plane, self.judged = np.array(w.numbers)[k], _spread_out(sure, c, g.shape)
        home, mine = kept['home'], blur(g, 1.5)
        far = (mine > np.maximum(OVER * home, home + LEAST)) & self.judged
        self.over = np.where(far, mine - home, 0).astype(np.float32)
        self.share = float(far[self.judged].mean()) if self.judged.any() else float('nan')

    def __repr__(self):
        if not self.judged.any():
            return 'In no cell does a plane stand out as sharp: nothing was judged.'
        return (f'{self.share:.3%} of the judged pixels are brighter than any plane near the sharp one; '
                f'{self.judged.mean():.0%} of the place was judged.')


@call
def foreign(w, light):
    """Finds light in a picture that no plane near the sharp one holds.

    When: There is a bright smear or a coloured veil on the skin. Did it come from planes far away?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: light from elsewhere, veil, smear, glow, blurred glint pasted in, bokeh, haze, false colour patch, wrong plane, did my
        cure bring in light
    Arguments:
        w (a window): what `window` gave.
        light (a picture): [i, j, red green blue] over the window's place, in sensor steps, or a merge that
            holds one.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['plain skin'], size=192, store=m.store)
        veiled = w.whole.copy()
        veiled[80:112, 80:112] *= 2                      # a patch of light that no plane has
        f = foreign(w, veiled)
        print(foreign(w, w.whole), f)
        numpy.dstack([f.over] * 3)
    Gives: .share, the share of the judged pixels where green, blurred by 1.5 px, lies over the brightest of
        the 17 planes round the sharp one by a fifth and by 3 sensor steps; .over, by how much at each
        pixel; .judged, where that was looked for; .plane, the sharp plane of each cell of 48 px. Hold it
        beside the same figure of the merge before your change.
    Costs: every plane is read twice at the first asking of a window; then seconds.
    Cannot: see a flat patch no brighter than the planes: texture does. A flat dark disc reads 0.000. Nor
        see foreign light that is under a fifth of the light at home, or under 3 sensor steps. It is fooled
        by a glint that is blurred in one of those 17 planes themselves: its disc counts as at home, however
        far over the skin it lies. And where the sharp plane is not the right one, true light can count as
        foreign: .plane says which it took. It judges green alone; texture and your eye tell the rest. This
        call moves to the shelf when a shelf tool can take a window.
    Near: texture, by_size, noise_in
    """
    return Foreign(w, light)


class Noise:
    """The noise that a merge lets through, by its weights. `now`, [i, j], is its spread in green round each
    pixel, in sensor steps (DN); `today` the same for the merge without your functions, None where there
    were none; `one` what a single plane with this light has. `drawn` is how many times noise was drawn."""

    def __init__(self, now, today, one, drawn):
        self.now, self.today, self.one, self.drawn = now, today, one, drawn

    def __repr__(self):
        out = f'The noise is {np.median(self.now / self.one):.2f} of that of a single plane at the median'
        if self.today is None:
            return out + '.'
        r = self.now / np.maximum(self.today, .05)
        return (f'{out}, and {np.median(r):.3f} times today\'s; 1 pixel in 20 is over {np.percentile(r, 95):.2f} times '
                'today\'s.')


@call
def noise_in(a, draws=2, seed=1):
    """Measures the noise that a merge from replay lets through, from its weights.

    When: My cure brought the skin back. Is what came back detail, or did it only average fewer shots?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: noise, noisier, noisier than, more grain than, grainy, is it noise or detail, how many planes are averaged, signal to noise, price of a cure, cleaner,
        grain of a merge, grain of an arm, grain in dark skin, more grain, grain against the noise model, noise of the merge
    Arguments:
        a (a merge from `replay`): with your functions, or without.
        draws (a count): how many times fresh noise is drawn. More makes the figures steadier.
        seed (a number): the same one draws the same noise.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['plain skin'], size=192, store=m.store)
        first = lambda h: {s: (h.weights[s] == h.weights[s].max(0)) * 1.0 for s in range(3)}     # the top plane alone
        n = noise_in(replay(w, vote=first, choose=lambda h: {s: 1 for s in range(3)}))
        print(n)
        numpy.dstack([numpy.hstack([n.today, n.now])] * 3)
    Gives: .now, the spread of the noise in green round each pixel, in sensor steps; .today, the same of the
        merge without your functions; .one, that of one plane with this light. Noise of the strength that
        the window knows is drawn anew for every plane and site and sent through the merge with the weights
        as they were, before the clamp. So detail that came back does not count as noise, as it does when
        the spread within a patch is measured. The print is for the whole place: take n.now / n.today inside
        your mask.
    Costs: for each draw as much as one replay, twice with functions of yours. The memory of `replay`, and
        no fold.
    Cannot: see an unsteady choice. The weights stand still while the noise is drawn, so a rule that takes
        another plane in every other pixel because of noise passes here. For that, merge the even planes and
        the odd ones apart and compare: with choose=1 and, as weights, h.chosen[s] times each plane's share
        plus an n-th of the rest; two votes alone leave the averaged part the same in both. It is told
        before the clamp. Where the clamp writes, nothing of this reaches the picture: ask written_by first,
        above all on dark ground. Noise between neighbours that the placing made is not drawn. A picture
        that is only an array is refused: it takes the weights. This call moves to the shelf when a shelf
        tool can take a window.
    Near: replay, texture, by_size
    """
    from .replay import Replayed
    if not isinstance(a, Replayed):
        raise TypeError('noise_in takes what replay(w, ...) gave: it needs the weights, and an array has none')
    if a.light.ndim != 3:
        raise ValueError('the window has one colour a pixel, as a stack of single shots gives: these measures need three')
    return Noise(*a._noise(int(draws), int(seed)), int(draws))


class Seam:
    """What the edge of a change shows. Each number is for a piece of the edge, 16 px long: `step` is how
    much more the light changes across it than the reference's does, as a share of the light there; `beside`
    the same along the edge moved 8 px in and out, where no change begins, so it says how large such a step
    is by itself. `arcs` counts the pieces that were judged and `dropped` those left out because something
    brighter than `glint` stands within 6 px. Pieces in light under 5 sensor steps, or with under 12 pixels
    on a side, are left out uncounted."""

    def __init__(self, step, beside, dropped, glint):
        self.step, self.beside, self.dropped, self.glint = step, beside, dropped, glint
        self.arcs = len(step)

    def __repr__(self):
        left = f'{self.dropped} more were left out for something over {self.glint:.0f} beside them'
        if not self.arcs:
            return f'No piece of the edge was judged; {left}.'
        few = ' Over half were left out: this says little.' if self.dropped > self.arcs else ''
        near = f', and {np.quantile(np.abs(self.beside), .9):.1%} beside it' if len(self.beside) else ''
        return (f'{self.arcs} pieces of the edge: a step of {np.median(self.step):+.1%} of the light at the median; 1 in 10 is '
                f'over {np.quantile(np.abs(self.step), .9):.1%}{near}. {left}.{few}')


def _grown(m, r):
    """The mask, grown by r pixels each way, in a square."""
    for axis in (0, 1):
        n = m.shape[axis]
        c = np.concatenate([np.zeros_like(m[:1] if axis == 0 else m[:, :1], int), np.cumsum(m, axis)], axis)
        i = np.arange(n)
        lo, hi = np.maximum(i - r, 0), np.minimum(i + r + 1, n)
        m = np.take(c, hi, axis) - np.take(c, lo, axis) > 0
    return m


def _steps(v, m, ref, glint):
    inside, outside = m & _grown(~m, SIDE), ~m & _grown(m, SIDE)
    i, j = np.indices(m.shape)
    key = np.where(inside | outside, (i // ARC) * (m.shape[1] // ARC + 1) + j // ARC, -1).ravel()
    hot = _grown(np.maximum(v, ref) > glint, 6).ravel()
    order = np.argsort(key, kind='stable')
    order = order[key[order] >= 0]
    out, dropped = [], 0
    for one in np.split(order, np.flatnonzero(np.diff(key[order])) + 1):
        a, b = one[inside.ravel()[one]], one[outside.ravel()[one]]
        if len(a) < 12 or len(b) < 12:
            continue
        light = float(np.median(ref.ravel()[one]))
        if light < 5:
            continue
        if hot[one].any():
            dropped += 1
            continue
        step = [np.median(p.ravel()[a]) - np.median(p.ravel()[b]) for p in (v, ref)]
        out.append((step[0] - step[1]) / light)
    return np.array(out), dropped


@call
def seam(light, mask, reference, *, glint=2000):
    """Measures whether the edge of a change shows as a step in the light.

    When: I changed a part of the picture through a mask. Can one see where the change begins?
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: edge of the mask, border, join, blend, visible line, step, patch shows, transition, outline of a repair, halo at the
        edge
    Arguments:
        light (a picture): [i, j, red green blue], in sensor steps, or a merge that holds one. A master has 1.0 at the
            sensor's white: give it times the white above black, 14848 steps on the A7CR.
        mask (0 to 1): [i, j], where the change is. Its edge is where it passes a half.
        reference (a picture): the same place without that edge: the sharp plane, or your change made
            everywhere. What the skin itself does across the edge is taken from it.
        glint (sensor steps): pieces of the edge with something brighter within 6 px are left out, and
            counted.
    Example:
        import numpy
        m = made_stack()                                 # a small beetle that a program drew
        w = window(m.stack, at=m.places['plain skin'], size=192, store=m.store)
        mask = numpy.zeros(w.shape)
        mask[50:140, 60:130] = 1
        patched = w.whole * (1 + .08 * mask[..., None])  # a patch, a twelfth brighter
        s = seam(patched, mask, w.whole)
        print(s)
        patched * [2, 1, 1.6]
    Gives: .step, a number for each piece of the edge, 16 px long: by how much of the light it steps more
        than the reference does; .beside, the same along the edge moved 8 px in and out, where nothing
        begins; .arcs, how many were judged; .dropped, how many a glint put out. Pieces in light under 5
        sensor steps, or with under 12 pixels on a side, are left out uncounted: an edge on black ground is
        not judged. A seam stands out when .step is larger than .beside.
    Costs: seconds.
    Cannot: see a step that lies where it left pieces out: with a glint beside every piece it judges none
        and says so. In a review 12 of 37 pieces round one pit were left out. Read .dropped before you trust
        a small .step. It is fooled by a reference that has the same step, by a change that is soft over
        more than 3 px, and at the median by a step that is brighter and darker by turns: its 1 in 10 tells
        that one. It judges green alone, and not whether the texture changes there: texture does. This call
        moves to the shelf when a shelf tool can take a window.
    Near: texture, replay, foreign
    """
    its, other = (getattr(a, '_place_of', None) for a in (light, reference))
    if its and other and its != other:
        raise ValueError('the picture and the reference are of two windows, or of two places: they must be one place')
    v, ref = (_green(np.asarray(getattr(a, 'light', a))) for a in (light, reference))
    m = np.asarray(mask) > .5
    if not v.shape == ref.shape == m.shape:
        raise ValueError(f'the picture is {v.shape}, the reference {ref.shape} and the mask {m.shape}: they must be one place')
    if m.all() or not m.any():
        raise ValueError('the mask has no edge: it passes a half nowhere')
    step, dropped = _steps(v, m, ref, glint)
    moved = [_steps(v, q, ref, glint)[0] for q in (_grown(m, 8), ~_grown(~m, 8)) if q.any() and not q.all()]
    return Seam(step, np.concatenate(moved) if moved else np.zeros(0), dropped, float(glint))
