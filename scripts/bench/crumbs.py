"""What lies on the ground and is not the animal: dust, crumbs, fibres."""
import cv2
import numpy as np

from .help import call
from .outline import LOW, Outline, comps, disc, hits, measure, outline


@call
def crumbs(what, *, animal=None):
    """A draft: finds dust, crumbs and fibres on bare ground, but few near the animal.

    When: Which specks on the black ground are dirt? I want them as a list, and none of its hairs in it.
    Changes: nothing. It never asks.
    Group: Beside the calls
    Asked as: crumbs, dust, specks, fibre, fibres, lint, dirt on the background, dirt on the ground, stray light, clean the ground,
        clean the background, what lies beside the animal, find crumbs
    Arguments:
        what (a photograph, a file, or an array): as outline takes it.
        animal (an outline): what outline(what) gave, if you have it. Without it the outline is found first.
    Example:
        found = crumbs(stack('made'))
        print(len(found), found.lit)
        found
    Gives: a list of crumbs, the largest first, each with .kind ('speck', 'clump' or 'fibre'), .x, .y, .box, .long, .wide, .px,
        .light and .mask, which cover takes. .mask is the mask of all, .lit counts their pixels, .animal is the outline.
    Costs: what outline costs, and seconds.
    Cannot: find most of what lies near the animal: of planted crumbs it found all from 32 px off, all but the fibres at 16 px,
        9 of 42 at 8 px, 3 of 36 between hairs, and none on the animal. It cannot find dirt on the animal, or what touches it: that belongs to the outline, and o.unsure may name it. A fibre
        that comes nearer to the animal than 40 px may be taken for a hair, and then o.unsure names it. Anything else that near may be left out.
        Tell a very faint hair of the animal from a fibre, once its root is lost in the dark: look at a fibre before you cover it.
    Near: outline, cover, look
    """
    if animal is not None and not isinstance(animal, Outline):
        raise TypeError(f'animal= takes what outline(...) gave, not {type(animal).__name__}')
    return Crumbs(animal or outline(what))


class Crumb:
    """One thing on the ground. `kind`: 'speck', up to 12 px across, 'fibre', much longer than wide, or 'clump'; `x`, `y`, a pixel in
    it; `box`, left, top, width, height; `long`, `wide` and `px` in pixels; `light`, its lightest, in steps of the sensor over the
    ground; `mask`, its own mask in `box`; `whole()`, the same at the size of the picture."""

    _called = 'crumb'

    def __init__(self, x, y, box, on, light, size):
        self.long, self.wide = (round(float(v), 1) for v in measure(on))
        self.kind = 'fibre' if self.long >= 30 and self.long >= 5 * self.wide else 'speck' if max(box[2:]) <= 16 else 'clump'
        self.x, self.y, self.box, self.mask, self.px = x, y, box, on.astype(np.uint8), int(on.sum())
        self.light, self._size = light, size

    def whole(self):
        """The mask at the size of the picture, [y, x], 0 or 1."""
        x, y, w, h = self.box
        m = np.zeros(self._size[::-1], np.uint8)
        m[y:y + h, x:x + w] = self.mask
        return m

    def __repr__(self):
        return f'{self.kind:6} at ({self.x}, {self.y}), {self.long:.0f} x {self.wide:.0f} px, {self.light:.0f} steps over the ground'


class Crumbs(list):
    """The crumbs of a picture, the largest first. `mask`, all of them, [y, x]; `lit`, how many pixels they cover; `animal`, the
    outline; `fringe`, lit pixels that lie against the outline and belong to nobody's list."""

    _called = 'crumbs'

    def __init__(self, o):
        lit, (W, H) = o.lit, o.size
        apart = cv2.dilate(o.body, disc(3))
        k, lab, st, mid = comps(lit > LOW)
        touch = hits(lab, apart, k) > 0
        touch[0] = True
        self.fringe = int(((lit > LOW) & (o.body == 0) & touch[lab]).sum())
        for i in np.flatnonzero(~touch & (st[:, 4] >= 9)):
            x, y, w, h, _ = (int(v) for v in st[i])
            c = np.s_[y:y + h, x:x + w]
            on = lab[c] == i
            light = float(lit[c][on].max())
            if light < 2 * LOW:
                continue
            ys, xs = np.nonzero(on)
            j = np.argmin((ys + y - mid[i][1]) ** 2 + (xs + x - mid[i][0]) ** 2)
            self.append(Crumb(int(xs[j] + x), int(ys[j] + y), (x, y, w, h), on, light, o.size))
        self.sort(key=lambda c: -c.px)
        self.animal, self.lit = o, sum(c.px for c in self)

    @property
    def mask(self):
        m = np.zeros(self.animal.size[::-1], np.uint8)
        for c in self:
            x, y, w, h = c.box
            m[y:y + h, x:x + w] |= c.mask
        return m

    def __repr__(self):
        n = len(self)
        if not n:
            return f'nothing lies on the ground of {self.animal.said}'
        return '\n'.join([f'{n} thing{"s" * (n > 1)} on the ground of {self.animal.said}, {self.lit:,} px of it lit:']
                         + [f'  {c}' for c in self[:30]] + ([f'  and {n - 30} smaller'] if n > 30 else [])
                         + ['cover(file, them, out=...) takes them off a finished picture. Look at each first: look(file, at=(x, y))'])
