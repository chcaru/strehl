"""along(planes, line): a stack of planes cut open along a line, as a slice of a cake shows its layers.

`look(w.planes, along=[(x0, y0), (x1, y1)])` of the design is this; `look` itself is step P1's file.
"""
import numpy as np

from .detail import picture, sample, save_png


def along(planes, line, *, wide=1, tall=4):
    """Cuts `planes` (`w.planes`, or any list of arrays [i, j] or [i, j, 3]) along `line`, two points
    (x, y): addresses in the upright full-size picture for a window's planes, columns and rows for
    other arrays. A row of the cut is a plane, the first on top; a column is one pixel along the line.
    `wide` averages so many pixels across the line. `tall` draws each plane so many pixels high."""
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
    line there, which draws the surface. `save('file.png', stops=0)` draws it."""

    def __init__(self, light, numbers, at, tall):
        self.light, self.numbers, self.at, self.tall = light, numbers, at, tall
        self.arrays = {'cut': light}

    @property
    def sharp(self):
        g = self.light[..., min(1, self.light.shape[2] - 1)]
        step = np.pad(np.abs(np.diff(g, axis=1)), ((0, 0), (4, 5)), 'edge')
        near = np.stack([step[:, q:q + g.shape[1]] for q in range(9)]).mean(0)
        return np.array(self.numbers)[near.argmax(0)]

    def save(self, file, stops=0.0):
        colours = self.light if self.light.shape[2] == 3 else self.light[..., 0]
        return save_png(picture(np.repeat(colours, self.tall, 0), stops), file)

    def __repr__(self):
        (x0, y0), (x1, y1) = self.at[0], self.at[-1]
        return (f'{len(self.numbers)} planes, {self.numbers[0]} on top to {self.numbers[-1]}, cut from {x0:.0f}, '
                f'{y0:.0f} to {x1:.0f}, {y1:.0f}: {len(self.at)} pixels long')
