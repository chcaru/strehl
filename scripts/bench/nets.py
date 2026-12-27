"""The net: a mesh of one pixel on and one off that a merge wrote and no plane holds, as beside bright glints.

`price` asks it for a row. The measure is the reviewer's of the glint net (`experiments/quality-fixes-2026-12-18/reviews/qf-glintnet`): what tells
the four pixels of a square of 2 x 2 apart, by columns, by rows and by turns, less the slope of the light, averaged over 16 px. Texture that a plane
holds is never a net, for the range of all planes is the measure."""
import cv2
import numpy as np

BOX, OVER, SURE = 8, 1., 1.         # squares of 2 px that are averaged; a net is over so much of the light, %; and over so many times the noise
                                    # of one shot in that mean. The reviewer took 3: that finds a third of a net of 4 %, and 1 finds nearly half
DIMMEST = 30.                       # sensor steps: of darker light a share says nothing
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
