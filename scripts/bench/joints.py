"""Bones that turn: where each pixel of a part comes from when its joints go elsewhere.

Every bone carries the skin about it as one stiff piece. At a joint the middle line of the part leaves the one bone and joins the other by an arc that begins and ends equally far from the joint, 1.5 half widths of the part where the bones are long enough. So a bone that does not turn does not move at all, and the skin right at a joint comes in by a few pixels where the bend grows sharper: 3.5 px for a leg 33 px wide that bends by 25 degrees more, and wider parts by as much more.
A pixel is told by where the middle line passes it and by how far beside that line it lies; in the new pose it stands at the same place of the new line. So the inner side of a bend is squeezed evenly and the outer side
stretched evenly, and nothing is creased. The way back is the same rule with the joints given the other way round, to the last digits, so a part that is moved and moved back differs by two resamplings and by nothing else."""
import numpy as np

TURN = 2 * np.pi
REACH = 1.5                     # half widths of the part: from a joint to where its arc begins
MOST = .48                      # and no more than this share of the shorter bone beside it
STEP = 1.5                      # half widths are taken in steps, each so many times the one before: a part that is measured again after a move, a little wider or narrower, bends by the same arc
LEAST = 4.                      # pixels: the smallest half width


def chain(points, name='joints'):
    """A list of joints, checked: [n, x y]."""
    p = np.asarray(points, np.float64)
    if p.ndim != 2 or p.shape[1] != 2 or not len(p) or not np.isfinite(p).all():
        raise ValueError(f'{name} is a list of places, [(x, y), ...], not {points!r}')
    if len(p) > 1 and np.hypot(*np.diff(p, axis=0).T).min() < 2:
        raise ValueError(f'two {name} that follow each other lie under 2 px apart: a bone needs a length')
    return p


def lengths(p):
    return np.hypot(*np.diff(p, axis=0).T)


def _angles(p):
    d = np.diff(p, axis=0)
    return np.arctan2(d[:, 1], d[:, 0])


def _short(a):
    """An angle, the short way round."""
    return (a + np.pi) % TURN - np.pi


def turns(p, q):
    """By how many degrees each bone turns from `p` to `q`, the short way."""
    return np.degrees(_short(_angles(q) - _angles(p)))


def posed(p, q, strength=1., stretch=False):
    """Where the joints `p` come to lie on their way to `q`: each bone turned by `strength` of its angle, the first joint gone as far. A bone keeps its length;
    `stretch=True` lets it take that of `q`."""
    first, long = p[0] + (q[0] - p[0]) * strength, lengths(p)
    if stretch:
        long = long * (lengths(q) / long) ** strength
    a = _angles(p) + np.radians(turns(p, q)) * strength
    return np.concatenate([first[None], first + np.cumsum(np.stack([np.cos(a), np.sin(a)], 1) * long[:, None], 0)]) if len(p) > 1 else first[None]


def widths(mask, at, p):
    """The half width of a part at each inner joint, out of its mask, whose first pixel stands at `at`: in steps, so that it is the same after a move."""
    i, j = np.nonzero(np.asarray(mask) > .5)
    x, y, out = j + float(at[0]), i + float(at[1]), []
    long = lengths(p)
    for k in range(1, len(p) - 1):
        near = min(long[k - 1], long[k])
        best = []
        for a, b in ((p[k], p[k - 1]), (p[k], p[k + 1])):                       # along each of the two bones, a little way from the joint, where the other does not reach
            d = (b - a) / np.hypot(*(b - a))
            t, side = (x - a[0]) * d[0] + (y - a[1]) * d[1], np.abs((x - a[0]) * d[1] - (y - a[1]) * d[0])
            on = (t > .3 * near) & (t < .7 * near) & (side < near)
            if on.sum() > 20:
                best.append(float(np.percentile(side[on], 98)))
        wide = max(max(best, default=LEAST), LEAST)
        out.append(float(LEAST * STEP ** np.round(np.log(wide / LEAST) / np.log(STEP) + .25)))
    return out


class Bend:
    """The joints `p` laid onto `q`. `half`: the half width of the part at each inner joint. `back(x, y)`: where the light at a place of the new pose stood in the old one. `there(x, y)`: the other way. The one undoes the other."""

    def __init__(self, p, q, half=None):
        self.p, self.q = np.asarray(p, np.float64), np.asarray(q, np.float64)
        if self.p.shape != self.q.shape:
            raise ValueError(f'{len(self.p)} joints cannot be laid onto {len(self.q)}: name as many')
        n = max(len(self.p) - 2, 0)
        half = np.full(n, LEAST) if half is None else np.asarray(half, np.float64)
        if len(self.p) > 1:
            long, self.grow = lengths(self.p), lengths(self.q) / lengths(self.p)
            far = np.minimum(REACH * half, MOST * np.minimum(long[:-1], long[1:]))
            # the arc in the new pose grows with the two bones beside it; what is left of each bone between its arcs is drawn out evenly
            self.near = far, far * np.sqrt(self.grow[:-1] * self.grow[1:])
        self.half = half

    @property
    def still(self):
        return bool(np.abs(self.p - self.q).max() < 1e-9)

    @property
    def tight(self):
        """The inner joints where the part is wider than its arc can carry, before or after: there its inner side folds over."""
        if len(self.p) < 3:
            return []
        bad = np.zeros(len(self.p) - 2, bool)
        for p, long in ((self.p, self.near[0]), (self.q, self.near[1])):
            a = np.abs(_short(np.diff(_angles(p))))
            bad |= long / np.maximum(np.tan(np.minimum(a, 3.1) / 2), 1e-9) < self.half
        return [int(k) + 1 for k in np.flatnonzero(bad)]

    def back(self, x, y):
        return self._through(self.q, self.p, self.near[1], self.near[0], 1 / self.grow, x, y) if len(self.p) > 1 else _rigid(self.q, self.p, 0, np.asarray(x, np.float64), np.asarray(y, np.float64))

    def there(self, x, y):
        return self._through(self.p, self.q, self.near[0], self.near[1], self.grow, x, y) if len(self.p) > 1 else _rigid(self.p, self.q, 0, np.asarray(x, np.float64), np.asarray(y, np.float64))

    def stiff(self, bone):
        """The turn of one bone alone: a function of x, y, from the old pose to the new one."""
        return lambda x, y: _rigid(self.p, self.q, int(np.clip(bone, 0, max(len(self.p) - 2, 0))), np.asarray(x, np.float64), np.asarray(y, np.float64))

    def bone(self, x, y):
        """Which bone of the old pose lies nearest to a place."""
        if len(self.p) < 2:
            return 0
        a, d = self.p[:-1], np.diff(self.p, axis=0)
        t = np.clip(((x - a[:, 0]) * d[:, 0] + (y - a[:, 1]) * d[:, 1]) / (d ** 2).sum(1), 0, 1)
        return int(np.argmin(np.hypot(x - a[:, 0] - t * d[:, 0], y - a[:, 1] - t * d[:, 1])))

    @staticmethod
    def _through(p, q, near_p, near_q, grow, x, y):
        """From the pose `p` to `q`. near_: how far from each inner joint its arc begins and ends."""
        x, y = np.asarray(x, np.float64), np.asarray(y, np.float64)
        n, ap, aq, lp, lq = len(p) - 1, _angles(p), _angles(q), lengths(p), lengths(q)
        best, ox, oy = np.full(x.shape, np.inf), np.zeros(x.shape), np.zeros(x.shape)
        ends = lambda near, long, k: (near[k - 1] if k else 0., long[k] - (near[k] if k < n - 1 else 0.))

        def take(far, u, v):
            on = far < best
            best[on], ox[on], oy[on] = far[on], np.broadcast_to(u, x.shape)[on], np.broadcast_to(v, x.shape)[on]

        for k in range(n):                                                      # the stiff middle of each bone. The first and the last go on past their ends
            c, s = np.cos(ap[k]), np.sin(ap[k])
            t, d = (x - p[k, 0]) * c + (y - p[k, 1]) * s, -(x - p[k, 0]) * s + (y - p[k, 1]) * c
            (lo, hi), (lo_, hi_) = ends(near_p, lp, k), ends(near_q, lq, k)
            out = np.maximum(np.maximum(lo - t if k else -np.inf, t - hi if k < n - 1 else -np.inf), 0)
            t, d_ = lo_ + (t - lo) * (hi_ - lo_) / (hi - lo), d * grow[k]
            c, s = np.cos(aq[k]), np.sin(aq[k])
            take(np.hypot(out * 1e3, d), q[k, 0] + t * c - d_ * s, q[k, 1] + t * s + d_ * c)        # outside its own stretch only where nothing else is
        for j in range(1, n):                                                   # the arc at each joint between two bones
            u, d, ok = _on_arc(p[j], ap[j - 1], ap[j], near_p[j - 1], x, y)
            wide = grow[j - 1] ** (1 - u) * grow[j] ** u
            take(np.where(ok, np.abs(d), np.inf), *_of_arc(q[j], aq[j - 1], aq[j], near_q[j - 1], u, d * wide))
        return ox, oy


def _arc(a, b, near):
    """(the turn at a joint, the radius of its arc)."""
    turn = _short(b - a)
    turn = turn if abs(turn) > 1e-6 else 1e-6
    return turn, near / np.tan(turn / 2)


def _on_arc(joint, a, b, near, x, y):
    """Where a place stands on the arc: the share of it passed, how far beside it, and whether it lies there at all."""
    turn, r = _arc(a, b, near)
    c, s, sign = np.cos(a), np.sin(a), np.sign(r)
    u, v = (x - joint[0]) * c + (y - joint[1]) * s + near, -(x - joint[0]) * s + (y - joint[1]) * c - r
    share = np.arctan2(u * sign, -v * sign) / turn
    return share, r - sign * np.hypot(u, v), (share >= 0) & (share <= 1)


def _of_arc(joint, a, b, near, share, d):
    turn, r = _arc(a, b, near)
    c, s = np.cos(a), np.sin(a)
    X, Y = -near + (r - d) * np.sin(share * turn), r - (r - d) * np.cos(share * turn)
    return joint[0] + X * c - Y * s, joint[1] + X * s + Y * c


def _rigid(p, q, k, x, y):
    if len(p) < 2:
        return x + q[0, 0] - p[0, 0], y + q[0, 1] - p[0, 1]
    turn, grow = np.radians(turns(p, q))[k], (lengths(q) / lengths(p))[k]
    c, s, u, v = np.cos(turn) * grow, np.sin(turn) * grow, x - p[k, 0], y - p[k, 1]
    return q[k, 0] + c * u - s * v, q[k, 1] + s * u + c * v
