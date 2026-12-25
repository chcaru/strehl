"""along(planes, line): a stack of planes cut open along a line, as a slice of a cake shows its layers.

`look(w.planes, along=[(x0, y0), (x1, y1)])` of the design is this; `look` itself is step P1's file.
"""
import numpy as np

from .detail import picture, sample, save_png
from .help import call


@call
def along(planes, line, *, wide=1, tall=4):
    """Cuts every plane open along one line, and lays the cuts under each other.

    When: Something bright spreads its light through the planes. Show me the stack from the side.
    Changes: nothing. Only `.save('file.png')` writes a file, and refuses a name that is taken. It never asks.
    Group: See
    Asked as: from the side, side view, slice, cross section, profile, cut open, through the focus, depth, spread of light,
        cone, hourglass, blur of a glint, where does the light come from, which plane is the surface in
    Arguments:
        planes (the planes of a window, w.planes, or a list of arrays [i, j] or [i, j, 3]): what is cut.
        line (two points, [(x, y), (x, y)]): with w.planes, pixels of the full-size picture standing upright; with
            other arrays, their columns and rows.
        wide (pixels): so many are averaged across the line.
        tall (pixels): how high .save draws each plane.
    Example:
        m = made_stack()                                 # a small beetle that a program drew
        x, y = m.places['mirror']                        # a bright mirror beside a pit
        w = window(m.stack, at=(x, y), size=200, store=m.store)
        cut = along(w.planes, [(x - 60, y), (x + 60, y)])
        print(cut)                                       # .save('cut.png') draws it
        cut.light
    Gives: a cut. .light[k, q] is the light of plane .numbers[k] at the point .at[q] of the line, a point each pixel; the
        first plane is the top row. .sharp[q] is the plane whose light changes most along the line near that point.
        `.save('file.png', stops=1)` draws it, brighter by so many stops, and gives back the file's name.
    Costs: every plane is read once, one after another. No card.
    Cannot: follow a bent line, or leave the planes: a line that does is refused, and w.wide.planes reaches further.
        .sharp is no measure of depth: beside something bright it is the plane of that edge. why(w, x, y) compares
        planes round one pixel.
    Near: window, why, lost
    """
    (x0, y0), (x1, y1) = line
    w = getattr(planes, 'window', None)
    left, top = w.where(0, 0) if w is not None else (0, 0)
    n = int(round(np.hypot(x1 - x0, y1 - y0))) + 1
    if n < 2:
        raise ValueError(f'along= takes two different points, not {line}')
    t = np.linspace(0, 1, n)
    x, y = x0 + (x1 - x0) * t, y0 + (y1 - y0) * t
    aside = np.arange(wide) - (wide - 1) / 2
    col = x - left + aside[:, None] * (y1 - y0) / (n - 1)
    row = y - top - aside[:, None] * (x1 - x0) / (n - 1)
    cut = []
    for k in range(len(planes)):
        p = np.asarray(planes[k], np.float32)
        if row.min() < 0 or col.min() < 0 or row.max() > p.shape[0] - 1 or col.max() > p.shape[1] - 1:
            raise ValueError(f'the line {line} leaves the planes, which show x {left} to '
                             f'{left + p.shape[1] - 1} and y {top} to {top + p.shape[0] - 1}: open the window '
                             'there, or take w.wide.planes')
        colours = p[..., None] if p.ndim == 2 else p
        cut.append(np.stack([sample(colours[..., c], row, col).mean(0) for c in range(colours.shape[2])], 1))
    numbers = list(w.numbers) if w is not None else list(range(len(planes)))
    return Cut(np.array(cut, np.float32), numbers, np.stack([x, y], 1), tall)


class Cut:
    """Planes cut open. `light[k, q]` is plane `numbers[k]` at the point `at[q]` (x, y) of the line, a
    number a colour, in the planes' own unit; `sharp[q]` the plane whose light changes most along the
    line there, which draws the surface. `save('file.png', stops=0)` draws it, a plane `tall` pixels high.
    `arrays` holds the same light by name."""

    def __init__(self, light, numbers, at, tall):
        self.light, self.numbers, self.at, self.tall = light, numbers, at, tall
        self.arrays = {'cut': light}

    @property
    def sharp(self):
        """The number of the plane whose light changes most along the line near each point, 4 pixels either way."""
        g = self.light[..., min(1, self.light.shape[2] - 1)]
        step = np.pad(np.abs(np.diff(g, axis=1)), ((0, 0), (4, 5)), 'edge')
        near = np.stack([step[:, q:q + g.shape[1]] for q in range(9)]).mean(0)
        return np.array(self.numbers)[near.argmax(0)]

    def save(self, file, stops=0.0):
        """Draws the cut as a PNG, a plane `tall` pixels high, brighter by `stops`, and gives back the file's
        name. A file that is there already is refused."""
        colours = self.light if self.light.shape[2] == 3 else self.light[..., 0]
        return save_png(picture(np.repeat(colours, self.tall, 0), stops), file)

    def __repr__(self):
        (x0, y0), (x1, y1) = self.at[0], self.at[-1]
        return (f'{len(self.numbers)} planes, {self.numbers[0]} on top to {self.numbers[-1]}, cut from {x0:.0f}, '
                f'{y0:.0f} to {x1:.0f}, {y1:.0f}: {len(self.at)} pixels long')
