"""The net: a mesh of one pixel on and one off that a merge wrote and no plane holds, as beside bright glints.

`price` asks it for a row. The measure is the reviewer's of the glint net (`experiments/quality-fixes-2026-12-18/reviews/qf-glintnet`): what tells
the four pixels of a square of 2 x 2 apart, by columns, by rows and by turns, less the slope of the light, averaged over 16 px. Texture that a plane
holds is never a net, for the range of all planes is the measure."""
import cv2
import numpy as np

BOX, OVER, SURE = 8, 1., 1.         # squares of 2 px that are averaged; a net is over so much of the light, %; and over so many times the noise
                                    # of one shot in that mean. The reviewer took 3: that finds a third of a net of 4 %, and 1 finds nearly half
DIMMEST = 30.                       # sensor steps: of darker light a share says nothing
PAIRS, PART, REACH = 4, .5, 3       # a mesh: so many pairs of pixels in a row that all go one on, one off, over this part of what the square has too much;
                                    # and so many squares from it at most
PLANT, BESIDE, SEEN = 4., 32, .1    # the net put in on purpose, % of the light; its half side, px; found in less of it, the figure is not told


def _apart(a):
    """(what tells the four pixels of each square apart, [squares, squares, 9]; the light of the square, [.., .., 3])"""
    h, w = (n // 2 * 2 for n in a.shape[:2])
    p, q, r, s = (np.asarray(a[i:h:2, j:w:2], np.float32) for i, j in ((0, 0), (0, 1), (1, 0), (1, 1)))
    light = .25 * (p + q + r + s)
    e = np.pad(light, ((1, 1), (1, 1), (0, 0)), 'edge')
    across, down = .125 * (e[1:-1, 2:] - e[1:-1, :-2]), .125 * (e[2:, 1:-1] - e[:-2, 1:-1])
    return np.concatenate([.25 * (p - q + r - s) + across, .25 * (p + q - r - s) + down, .25 * (p - q - r + s)], -1), light


def _box(v, n):
    """The mean of n x n, of any number of layers."""
    return np.concatenate([np.atleast_3d(cv2.blur(v[..., k:k + 3], (n, n))) for k in range(0, v.shape[-1], 3)], -1)


class Held:
    """The range of that figure over every plane of a window, and the least noise of a plane. `see` a plane at a time."""

    def __init__(self, shape):
        h, w = (n // 2 for n in shape)
        self.high = np.zeros((h, w, 9), np.float32)             # 0 is in the range: a plain field has no pattern
        self.low, self.noise = np.zeros_like(self.high), np.full((h, w), np.inf, np.float32)

    def see(self, light, variance):
        v = _box(_apart(light)[0], BOX)
        np.maximum(self.high, v, out=self.high), np.minimum(self.low, v, out=self.low)
        h, w = self.noise.shape
        np.minimum(self.noise, np.asarray(variance, np.float32)[:2 * h:2, :2 * w:2], out=self.noise)

    def net(self, a):
        """By how much of the light, in %, each square of 2 px holds a pattern that no plane holds. It must stand in all four quarters of the
        16 px round it, so that one edge that the last clamp cut is none."""
        v, light = _apart(a)
        v = _box(v, BOX // 2)
        n = BOX // 4
        quarters = [np.roll(v, (i, j), (0, 1)) for i in (-n, n) for j in (-n, n)]
        least, most = np.minimum.reduce(quarters), np.maximum.reduce(quarters)
        sure = SURE * np.sqrt(cv2.blur(self.noise, (BOX, BOX)) / 2)[..., None] / BOX
        over = np.maximum(np.maximum(least - self.high, self.low - most) - sure, 0)
        out = 100 * (over / np.maximum(np.tile(_box(light, BOX), 3), DIMMEST)).max(-1)
        edge = 2 * BOX
        out[:edge] = out[-edge:] = out[:, :edge] = out[:, -edge:] = 0
        return out

    def meshed(self, a, net):
        """Which squares that hold too much, by `net`, have it of a mesh. Beside a hard edge a square has it too, of the edge: there one pair of
        pixels in a row parts, or two. In a mesh every pair does, and the same way, and its neighbours with it. The planes' own mesh is taken off."""
        h, w = (2 * n for n in self.noise.shape)
        a = np.asarray(a, np.float32)[:h, :w]
        light = np.maximum(cv2.GaussianBlur(a, (0, 0), 4)[::2, ::2], DIMMEST)
        turned = np.where(np.arange(max(h, w)) % 2, -1, 1).astype(np.float32)
        most = np.zeros(self.noise.shape, np.float32)
        for along, lines in ((1, 0), (0, 1)):
            u = np.moveaxis(a, along, 0)
            step = np.zeros_like(u)
            step[1:-1] = (2 * u[1:-1] - u[:-2] - u[2:]) / 4
            step[1::2] *= -1
            pairs = (step[:-1] + step[1:]) / 2                  # a slope is none
            n = len(pairs) - 2 * (PAIRS - 1)
            parts = [pairs[2 * k:2 * k + n] for k in range(PAIRS)]
            even = np.zeros_like(u)
            even[PAIRS:PAIRS + n] = np.maximum(np.minimum.reduce(parts), 0) + np.minimum(np.maximum.reduce(parts), 0)
            even = np.moveaxis(even, 0, along)
            across = turned[:h, None, None] if along else turned[None, :w, None]
            for kind, v in ((lines, even), (2, even * across)):         # lines, or a chequer
                v = np.abs(cv2.blur(v, (BOX, BOX))[::2, ::2])
                own = np.s_[..., 3 * kind:3 * kind + 3]
                most = np.maximum(most, ((v - np.maximum(self.high[own], -self.low[own])) / light).max(-1))
        most = 100 * cv2.dilate(most, np.ones((2 * REACH + 1,) * 2, np.uint8))
        return (net > OVER) & (most > PART * net)

    def found(self, a, places, most=20):
        """The share of a net of PLANT % of the light that is found, put into `a` at up to `most` places [(i, j)], spread over them all."""
        places = [p for p in places if all(BESIDE < v < n - BESIDE for v, n in zip(p, a.shape))]
        if not places:
            return None
        there = np.zeros(a.shape[:2], bool)
        for i, j in places[::max(len(places) // most, 1)]:
            there[i - BESIDE:i + BESIDE, j - BESIDE:j + BESIDE] = True
        y, x = np.indices(there.shape)
        mesh = np.where(there, (-1.) ** (x + y) * PLANT / 100, 0).astype(np.float32)[..., None]
        light = cv2.GaussianBlur(np.asarray(a, np.float32), (0, 0), 4)
        h, w = self.noise.shape
        return float((self.net(a + mesh * light) > OVER)[there[:2 * h:2, :2 * w:2]].mean())
