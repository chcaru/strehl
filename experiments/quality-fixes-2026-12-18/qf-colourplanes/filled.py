"""How a kept window's planes lie on the sensor: which laid rows of blue read a row that the camera filled in by itself, and where one place of the sensor lies in each plane.

A filled row R of the sensor feeds the rows R and R + 1 of a group of four shots, and a laid px reads four rows with a cubic. The numbers of how a plane lies, and where blue lies
against green, are those of the lane qf-filledrows and of its reader. A row counts as read
from a tenth of the weight on, wherever blue lies within DOUBT of a row of that place: an allowance, not a measurement."""
import pathlib
import struct
import tomllib

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parents[3]
WIDE, HIGH, DOUBT, LEAST = 9504, 6336, .05, .1
# blue against green, down the rows: (scale, shift in px), the profile and what each whole render measured on top (`probes/base.py` of impl/qf-review-filledrows)
BLUE = {"beetle": (205.6e-6 - 129.769e-6, .12832), "scarab": (205.6e-6 - 262.601e-6, .0823), "dragonfly": (205.6e-6 - 145.128e-6, .22418)}


def fed(every=None):
    """(rows of the picture that a filled row feeds, rows of the same rest of six that were read). `every`: a list of rows in the place of the camera's own, for a drawn scene."""
    if every is None:
        its = tomllib.loads((ROOT / 'crates/strehl-core/profiles/ilce-7cr.toml').read_text('utf-8'))['filled_sites']
        every = np.array(its['rows']) - its['active_area'][1]
    bad, like = np.zeros(HIGH + 8, bool), np.zeros(HIGH + 8, bool)
    like[1::6] = like[2::6] = True                              # every filled row has the rest 1 of six
    assert (every % 6 == 1).all()
    for d in (0, 1):
        bad[every + d] = True
    return bad, like & ~bad


def placed(path):
    """Scale and shift of every plane, from the map kept beside a window."""
    out = {}
    for line in open(path, encoding='utf-8'):
        t = line.split()
        if len(t) > 6 and t[0].isdigit() and t[1] == 'placed':
            out[int(t[0])] = [struct.unpack('>d', bytes.fromhex(v))[0] for v in t[2:6]]
    return out


def cubic(f):
    return np.array([-.5 * f + f * f - .5 * f ** 3, 1 - 2.5 * f * f + 1.5 * f ** 3, .5 * f + 2 * f * f - 1.5 * f ** 3, -.5 * f * f + .5 * f ** 3])


def reads(at, rows, least=LEAST, doubt=DOUBT):
    """For laid rows that lie at `at` of the sensor: does one read a tenth or more of its blue from one of `rows`?"""
    out = np.zeros(len(at), bool)
    for d in np.linspace(-doubt, doubt, 5):
        base = np.floor(at + d).astype(int)
        weight = np.abs(cubic(at + d - base))
        out |= sum(np.where(rows[np.clip(base - 1 + k, 0, len(rows) - 1)], weight[k], 0) for k in range(4)) >= least
    return out


class Lies:
    """For a place of a window, upright. `map_file`: the map of another window of the same render, where this one has none.

    `axis`: along which the sensor's rows follow each other in the upright picture. `bad(k)`, `like(k)`: for each step of that axis, does blue of plane k read a filled row; a read
    row of the same rest of six. `at(k)`: (scale, i, j), so that a place s of the sensor lies at scale * s + (i, j), s being counted from the far side where the picture is."""

    def __init__(self, w, animal, map_file=None, doubt=DOUBT):
        self.places, self.rows = placed(map_file or w.folder / 'map.txt'), fed()
        self.numbers, self.turn, (self.x, self.y, self.wide, self.high) = [int(n) for n in w.numbers], w.turn % 4, w._place
        self.axis, self.blue, self.doubt = self.turn % 2, BLUE[animal], doubt

    def _rows(self, k, which, doubt=None):
        t = self.places[self.numbers[k]]
        p = np.arange(self.y, self.y + self.high) - HIGH / 2
        out = reads(t[0] * p + 2 * t[3] + HIGH / 2 + self.blue[0] * p + self.blue[1], self.rows[which], doubt=doubt or self.doubt)
        return out[::-1] if self.turn in (2, 3) else out

    def bad(self, k):
        return self._rows(k, 0)

    def loose(self, k):
        """As `bad`, with blue's place in doubt by .25 of a row."""
        return self._rows(k, 0, .25)

    def like(self, k):
        return self._rows(k, 1) & ~self._rows(k, 0)

    def at(self, k):
        t = self.places[self.numbers[k]]
        down, along = (mid - (mid + 2 * shift) / t[0] - first for mid, shift, first in ((HIGH / 2, t[3], self.y), (WIDE / 2, t[2], self.x)))
        a, b = self.high - 1 - down, self.wide - 1 - along      # the place read from the far side; the sign of s does not matter, it is the same in every plane
        i, j = [(down, along), (b, down), (a, b), (along, a)][self.turn]
        return 1 / t[0], np.array([i, j])
