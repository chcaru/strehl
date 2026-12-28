"""The animal's outline, hairs and all, found by the bench itself: from a master, or from a finished picture on black."""
import json
import pathlib

import cv2
import numpy as np

from . import closed
from . import photograph as ph
from .help import call

DN = 14848.                                         # steps of the sensor from black to white
LOW, FALL = 7., .02                                 # an edge: steps over the ground beside it, and the share of the lightest near by
STEEP = 2.                                          # steps a pixel: an edge that climbs slower is glow or blur
FADES = .07                                         # glow loses this share of itself with each pixel, seen 12 px wide; dim skin less
BIG = .001                                          # share of the picture that a body fills at least
FAINT = 1.2                                         # steps that a faint hair stands over both its sides
Q = 4                                               # the coarse grid: one of its own for so many pixels


def g(a, s):
    return cv2.GaussianBlur(a, (0, 0), s)


def disc(r):
    return cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1,) * 2)


def comps(b, ways=8):
    return cv2.connectedComponentsWithStats(b.astype(np.uint8), connectivity=ways)


@call
def outline(what, *, out=None):
    """A draft of the animal's outline: keeps its hairs, takes in glow, bites into dark skin.

    When: I want the beetle cut from its black ground, every hair with it, and I do not want to draw it.
    Changes: nothing of the photograph. With out= it writes a new folder with alpha.npy, body.npy and outline.json in it: never
        over an old one, into a capture, or into what Strehl's desktop keeps. It never asks.
    Group: Beside the calls
    Asked as: outline, silhouette, contour, edge of the animal, matte, alpha, cut out, cutout, mask of the animal, hairs, bristles,
        legs, antennae, feelers, separate from the background, isolate the subject
    Arguments:
        what (a photograph, a file, or an array): from stack(...), whose master it takes; or the path of a finished picture
            on a black ground; or an array [y, x, 3] of linear light from 0 to 1.
        out (a path): the new folder for a row of a finish: alpha.npy, from 0 to 255 with a soft edge, and body.npy, 0 or 1.
    Example:
        S = stack('made')
        o = outline(S)
        print(o.alpha.shape, o.body.mean())
        o
    Gives: an outline: .alpha, .body, .unsure, .lit, .write(folder). help(o) says what each is. o alone prints
        the places that it is not sure of, the largest first. Each has x, y in the picture that you gave, and why.
    Costs: up to about 2 GB of memory for a picture of 60 million pixels, and no engine.
    Cannot: be cut with unseen: look at it and correct it first. On the merges of two beetles it lost no hair or leg, but it took
        in a rim of glow at 86 places, ground between hairs or claws at 37 and blurred things beside the animal at 18, and it
        still bites into skin at 13, most of it as dark as the glow beside it. On a butterfly it left out the faint ends of some
        hairs, and one thin hair. It cannot tell an animal from what it stands on, or from a second one: whatever is large and
        lighter than the ground is the animal. Skin as black as the ground is found by the specks on it, and an edge there is a guess: it says so. A
        blurred scrap that touches the animal stays in, and dust that touches it too. A picture whose ground is not dark is refused.
    Near: crumbs, cover, field, look
    """
    o = Outline(what)
    if out is not None:
        o.write(out)
    return o


class Unsure:
    """A place that the outline is not sure of. `name`; `x`, `y`, a pixel in it; `box`, left, top, width, height; `px`, how many
    pixels it covers; `why`, in words; `inside`, whether the outline took it in, or None where its edge runs through."""

    _called = 'place'

    def __init__(self, name, x, y, box, px, why, inside):
        self.name, self.x, self.y, self.box, self.px, self.why, self.inside = name, x, y, box, px, why, inside

    def __repr__(self):
        return f'{self.name:10} at ({self.x}, {self.y}), {self.box[2]} x {self.box[3]} px: {self.why}'


def lit(what):
    """The light of anything as strips of steps, [rows, columns, 3], and whether its ground was cut to black already."""
    if isinstance(what, ph.Stack):
        a, words = what.light, ph.label(what.master, what)
        return a.shape[:2], (lambda y0, y1: np.asarray(a[y0:y1], np.float32) * DN), False, words
    words = 'an array'
    if isinstance(what, (str, pathlib.Path)):
        path, words = pathlib.Path(what), pathlib.Path(what).name
        if not path.is_file():
            raise FileNotFoundError(f'{path} is no file. Give a photograph from stack(...), or the path of a finished picture')
        if path.suffix.lower() in ('.tif', '.tiff'):
            if ph.is_master(path):
                raise ValueError(f'{path.name} is a master and lies as the camera held it. Open it first: outline(stack({str(path)!r}))')
            a = ph.opened(path)
        else:
            a = cv2.imread(str(path), cv2.IMREAD_UNCHANGED)
            if a is None:
                raise ValueError(f'{path.name} is no picture that can be read here')
            a = a[..., ::-1] if a.ndim == 3 and a.shape[2] == 3 else a
    else:
        a = np.asarray(what)
    if a.ndim == 2:
        a = a[..., None]
    if a.ndim != 3 or a.shape[2] not in (1, 3, 4):
        raise ValueError(f'a picture is [rows, columns, 3], not {a.shape}')
    if a.dtype.kind == 'f':
        return a.shape[:2], (lambda y0, y1: _three(a[y0:y1]).astype(np.float32) * DN), None, words
    top = float(np.iinfo(a.dtype).max)

    def strip(y0, y1):
        v = _three(a[y0:y1]).astype(np.float32) / top
        return np.where(v <= .04045, v / 12.92, ((v + .055) / 1.055) ** 2.4).astype(np.float32) * DN
    return a.shape[:2], strip, None, words


def _three(a):
    return np.repeat(a, 3, 2) if a.shape[2] == 1 else a[..., :3]


def strips(H, step=512, pad=40):
    for y in range(0, H, step):
        a, b = max(y - pad, 0), min(y + step + pad, H)
        e = min(y + step, H)
        yield y, e, a, b, slice(y - a, e - a)


def hits(lab, on, k):
    """How many pixels of `on` each part of `lab` has. By rows, for numpy counts in 8 bytes a pixel."""
    n = np.zeros(k, np.int64)
    for y in range(0, lab.shape[0], 256):
        n += np.bincount(lab[y:y + 256][on[y:y + 256] > 0], minlength=k)
    return n


def _lines(v, long=25, aside=5):
    """How far the light along a line stands over the light on both its sides, the best of 16 directions."""
    best = np.full(v.shape, -np.inf, np.float32)
    r = long // 2 + 1
    ys, xs = np.mgrid[-r:r + 1, -r:r + 1].astype(np.float32)
    for q in range(16):
        dy, dx = np.sin(np.pi * q / 16), np.cos(np.pi * q / 16)
        t, u = xs * dx + ys * dy, ys * dx - xs * dy
        k = np.exp(-u ** 2 / 2) * np.clip(long / 2 + .5 - np.abs(t), 0, 1)
        on = cv2.filter2D(v, -1, (k / k.sum()).astype(np.float32), borderType=cv2.BORDER_REPLICATE)
        by, bx = dx * aside, -dy * aside
        side = [cv2.warpAffine(on, np.float32([[1, 0, s * bx], [0, 1, s * by]]), v.shape[::-1], flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP,
                               borderMode=cv2.BORDER_REPLICATE) for s in (1, -1)]
        best = np.maximum(best, on - np.maximum(*side))
    return best


class Outline:
    """The outline of an animal. `alpha`, 0 to 255 with a soft edge, and `body`, 0 or 1, both [y, x] at full size; `unsure`, a list
    of the places that it is not sure of, the largest first; `lit`, how far each pixel stands over the ground beside it, in steps of
    the sensor; `write(folder)` keeps the masks for a row of a finish; `said`, what it was made from."""

    _called = 'outline'

    def __init__(self, what):
        (H, W), strip, _, self.said = lit(what)
        if min(H, W) < 64:
            raise ValueError(f'a picture of {W} x {H} is too small for this')
        self.size = W, H
        self._pad = -H % Q, -W % Q
        self._light(strip, H, W)
        self._find()

    # ---- the light over the ground ----

    def _light(self, strip, H, W):
        ph_, pw = self._pad
        h, w = (H + ph_) // Q, (W + pw) // Q

        def full(y0, y1):
            c = strip(y0, min(y1, H))
            return np.pad(c, ((0, max(0, y1 - H)), (0, pw), (0, 0)), 'edge') if y1 > H or pw else c
        q, rough = np.empty((h, w, 3), np.float32), np.empty((h, w), np.float32)
        for y, e, a, b, i in strips(H + ph_):
            c = np.clip(full(a, b), -50, 4000)
            r = np.abs(g(c, 1.5) - g(c, 5)).max(-1)[i]
            rough[y // Q:e // Q] = r.reshape(-1, Q, w, Q).max((1, 3))
            q[y // Q:e // Q] = cv2.resize(c[i], (w, (e - y) // Q), interpolation=cv2.INTER_AREA)
        self.rough = rough
        n, edges = np.histogram(np.log(np.clip(rough, .02, None) + .01), 200)
        self.still = max(float(np.exp(edges[n.argmax()])), .06)         # how rough bare ground is
        if (q.max(-1) < 60).mean() < .02:
            raise ValueError('no dark ground: less than a fiftieth of this picture is dark. This finds an animal on a black ground')
        busy = cv2.medianBlur((rough > 6 * self.still).astype(np.uint8), 3)
        k, lab, st, _ = comps(cv2.morphologyEx(busy, cv2.MORPH_OPEN, disc(3)))
        big = st[:, 4] > max(1500 * h * w / 3.76e6, 60)
        big[0] = False
        shut = cv2.morphologyEx(np.pad(big[lab].astype(np.uint8), 20, mode='edge'), cv2.MORPH_CLOSE, disc(8))[20:-20, 20:-20]
        bare = cv2.erode((1 - cv2.max(shut, busy)) * (q.max(-1) < 200).astype(np.uint8), disc(1)).astype(np.float32)        # even, and dark
        if not bare.any():
            bare[q.max(-1) <= np.percentile(q.max(-1), 5)] = 1
        far, left = np.zeros_like(q), np.ones((h, w), np.float32)
        for s in (3, 8, 24, 72, 200, 800):          # the ground beside a place, or else from farther off
            k = 1 if s < 24 else 8 if s < 800 else 32
            small = max(w // k, 1), max(h // k, 1)
            d = cv2.resize(g(cv2.resize(bare, small, interpolation=cv2.INTER_AREA), s / k), (w, h))
            v = cv2.resize(g(cv2.resize(q * bare[..., None], small, interpolation=cv2.INTER_AREA), s / k), (w, h))
            t = left * (np.clip(d / .2, 0, 1) if s < 800 else (d > 0))
            far += v / np.maximum(d, 1e-5)[..., None] * t[..., None]
            left -= t
        over = np.empty((H + ph_, W + pw), np.float32)
        for y, e, a, b, i in strips(H + ph_):
            c = g(np.clip(full(a, b), -50, DN), 1.3)
            c -= cv2.resize(far[a // Q:-(-b // Q)], (W + pw, b - a), interpolation=cv2.INTER_LINEAR)
            over[y:e] = c.max(-1)[i]
        self._over = over

    @property
    def lit(self):
        return self._over[:self.size[1], :self.size[0]]

    # ---- the animal ----

    def _find(self):
        e, rough = self._over, self.rough
        (H, W), (h, w) = e.shape, rough.shape

        def up(b):
            return cv2.resize(b, (W, H), interpolation=cv2.INTER_NEAREST)

        def smooth(b):
            out = np.empty((H, W), np.uint8)
            for y, e_, a, z, i in strips(H):
                out[y:e_] = (g(cv2.resize(b[a // Q:z // Q].astype(np.float32), (W, z - a), interpolation=cv2.INTER_LINEAR), 3) > .5)[i]
            return out

        def down(a):
            return cv2.resize(a, (w, h), interpolation=cv2.INTER_AREA)
        rises = 20 * self.still
        top = g(cv2.dilate(cv2.resize(np.minimum(e, DN), (W // 8 or 1, H // 8 or 1), interpolation=cv2.INTER_AREA), disc(5)), 5)
        need = np.clip(top * FALL, LOW, 180)
        lim4, bright = cv2.resize(need, (w, h)), (e > cv2.resize(need, (W, H))).astype(np.uint8)
        e4, quiet = down(e), lim4 < 2.5 * LOW
        lit4 = (e4 > lim4).astype(np.uint8)

        # Skin as black as the ground shows by its specks: many small lights, each alone.
        k, lab, st, mid = comps(e > LOW)
        own = (st[:, 4] >= 6) & (st[:, 4] < 700)
        dots = np.zeros((h, w), np.float32)
        xy = (mid[own] / Q).astype(int)
        np.add.at(dots, (np.clip(xy[:, 1], 0, h - 1), np.clip(xy[:, 0], 0, w - 1)), 1)
        many = cv2.boxFilter(dots, -1, (31, 31), normalize=False)
        self.black = bool(np.percentile(many, 99) >= 3)
        many *= self.black
        del lab
        shell = np.zeros((h, w), np.uint8)
        if self.black:
            specks = (rough > rises) & quiet
            dense = cv2.blur(specks.astype(np.float32), (13, 13)) > .3
            shell = cv2.morphologyEx(np.pad(specks.astype(np.uint8) | (lit4 & quiet), 20, mode='edge'), cv2.MORPH_CLOSE, disc(3))
            shell = shell[20:-20, 20:-20] & dense & cv2.dilate((many >= 2.5).astype(np.uint8), disc(8))
            shell = smooth(cv2.erode(shell, disc(2)))

        made = cv2.medianBlur((rough > np.maximum(rises, .04 * cv2.resize(top, (w, h)))).astype(np.uint8), 3)
        near = cv2.dilate(cv2.max(made, lit4), disc(16))
        full = cv2.morphologyEx(((e > LOW) & (up(near) > 0)).astype(np.uint8) | (shell if self.black else 0), cv2.MORPH_OPEN, disc(1))
        loose = full & bright
        full = self._shut(self._largest(full), 2500)[0]

        # Glow round a bright rim is peeled off from outside, as deep as the edge is slow.
        wide = g(np.clip(e4, 0, 400), 12 / Q)
        falls = cv2.magnitude(cv2.Sobel(wide, cv2.CV_32F, 1, 0), cv2.Sobel(wide, cv2.CV_32F, 0, 1)) / 8 / Q > FADES * np.maximum(wide, 3)
        slow, dim = self._slow(full), 1 - (bright | up(made))
        deep = slow & up(falls.astype(np.uint8))
        for y, e_, a, z, i in strips(H, pad=64):
            d = cv2.distanceTransform(full[a:z], cv2.DIST_L2, 5)[i]
            dim[y:e_] = (dim[y:e_] > 0) & (d < np.where(deep[y:e_] > 0, np.float32(40), np.float32(6))) | (full[y:e_] == 0)
        del deep, bright
        k, lab, _, _ = comps(dim, 4)
        outer = hits(lab, 1 - full, k) > 2500
        outer[0] = False
        body = full & ~outer[lab] & 1
        del dim, lab
        half = cv2.resize(body, (W // 2, H // 2), interpolation=cv2.INTER_NEAREST)
        body |= full & up(cv2.morphologyEx(half, cv2.MORPH_CLOSE, disc(2))) & (e > LOW)
        body, gaps = self._shut(self._largest(body), 2500)

        if self.black:                              # what lies between specks and islands is skin
            b4 = (down((body | loose) * np.uint8(255)) > 130).astype(np.uint8) & cv2.dilate(down(body), disc(50))
            wide = cv2.morphologyEx(np.pad(b4, 60, mode='edge'), cv2.MORPH_CLOSE, disc(20))[60:-60, 60:-60]
            add = cv2.morphologyEx(wide & (1 - b4), cv2.MORPH_OPEN, disc(1))
            isles = comps(cv2.morphologyEx(b4 & (1 - down(body)), cv2.MORPH_OPEN, disc(1)))
            off, new = cv2.distanceTransform(1 - b4, cv2.DIST_L2, 5), np.zeros_like(b4)
            k, lab, st, _ = comps(add, 4)
            for i in range(1, k):
                x, y, ww, hh, n = st[i]
                c = np.s_[y:y + hh, x:x + ww]
                on = lab[c] == i
                deep = on & (off[c] > 2)
                share = ((rough[c][deep] > rises) & (e4[c][deep] < 3 * LOW)).mean() if deep.sum() > 8 else 0
                u = np.unique(isles[1][c][cv2.dilate(on.astype(np.uint8), disc(2)) > 0])
                there = int((isles[2][u[u > 0], 4] >= 12).sum())
                if n > 12 and (many[c][on].mean() >= 2.5 or share > .25 or there >= 3 or there == 2 and share > .15):
                    new[c] |= on.astype(np.uint8)
            k, lab, _, _ = comps(loose)
            hit = hits(lab, up(cv2.dilate(new, disc(3))), k) > 0            # an island that a bridge reaches is taken whole
            hit[0] = False
            body |= smooth(new) | hit[lab].astype(np.uint8)
            del lab
            body, gaps = self._shut(self._largest(body), 2500, many)

        hairs = self._loose(loose, body)
        for box, m, _ in hairs:
            body[box] |= m
        faint = self._faint(body)
        for box, m, _ in faint:
            body[box] |= m
        self.unsure = self._doubts(body, full, gaps, hairs, slow, faint)
        body = body[:self.size[1], :self.size[0]]
        self.body = body
        if not body.any():
            raise ValueError('nothing here is large and lighter than the ground: no animal was found')
        self.alpha = np.empty_like(body)
        for y, e_, a, z, i in strips(len(body)):
            soft = np.where(cv2.erode(body[a:z], disc(3)) > 0, 1, g(cv2.erode(body[a:z], disc(1)).astype(np.float32), .8))
            self.alpha[y:e_] = (soft[i] * 255 + .5).astype(np.uint8)
        self.rough = None

    def _slow(self, b):
        """Where the edge that lies nearest, within some 50 px, climbs slower than an edge does. By strips."""
        out = np.empty_like(b)
        for y, e_, a, z, i in strips(len(b), pad=64):
            out[y:e_] = (self._climb(self._over[a:z], b[a:z]) <= STEEP)[i]
        return out

    @staticmethod
    def _climb(e, b):
        """For each pixel, how steeply the light climbs at the edge that lies nearest to it, in steps a pixel."""
        slope = cv2.magnitude(cv2.Sobel(e, cv2.CV_32F, 1, 0), cv2.Sobel(e, cv2.CV_32F, 0, 1)) / 8
        slope[(e < LOW / 2) | (e > LOW * 3)] = 0
        ring = b & (1 - cv2.erode(b, disc(1)))
        v = cv2.dilate(slope, disc(5)) * ring
        n = cv2.boxFilter(ring.astype(np.float32), -1, (9, 9), normalize=False)
        v = cv2.boxFilter(v, -1, (9, 9), normalize=False) / np.maximum(n, 1)
        if not ring.any():
            return np.zeros_like(e)
        lab = cv2.distanceTransformWithLabels(1 - ring, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)[1]
        t = np.zeros(lab.max() + 1, np.float32)
        t[lab[ring > 0]] = v[ring > 0]
        return t[lab]

    def _largest(self, b):
        """Only what holds a thick part and is large: the animal, with all that hangs on it."""
        k, lab, st, _ = comps(b)
        hit = hits(lab, cv2.erode(b, disc(12)), k) > 0
        hit &= st[:, 4] > BIG * b.size
        hit[0] = False
        return hit[lab].astype(np.uint8)

    def _shut(self, b, most, many=None):
        """Shut the small holes. Gives back the mask and the larger gaps: (box, mask, shut?)."""
        k, lab, st, _ = comps(1 - b, 4)
        fill, gaps, (H, W) = st[:, 4] < most, [], b.shape
        fill[0] = False
        for i in np.flatnonzero(~fill[1:]) + 1:
            x, y, w, h, n = st[i]
            if x == 0 or y == 0 or x + w == W or y + h == H or n > .05 * b.size:
                continue
            on = np.pad((lab[y:y + h, x:x + w] == i).astype(np.uint8), 1)
            if self.black:
                r = cv2.distanceTransform(on, cv2.DIST_L2, 5).max()
                fill[i] = r < 100 or r < 250 and many is not None and many[y // Q:(y + h) // Q + 1, x // Q:(x + w) // Q + 1].mean() >= 1
            if n > 8 * most or not fill[i]:
                gaps.append((np.s_[y:y + h, x:x + w], on[1:-1, 1:-1], bool(fill[i])))
        return b | fill[lab].astype(np.uint8), gaps

    def _loose(self, loose, body):
        """Hairs whose root is too dark to see: thin, long, and and near the animal for its length."""
        rest = loose & (1 - cv2.dilate(body, disc(1)))
        off = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5)
        k, lab, st, _ = comps(rest)
        found = []
        for i in np.flatnonzero((st[:, 4] >= 60) & (st[:, 4] < 2e4)):
            if i == 0:
                continue
            x, y, w, h, n = st[i]
            c = np.s_[y:y + h, x:x + w]
            on = lab[c] == i
            if off[c][on].min() > 40:
                continue
            long, wide = measure(on)
            if long >= 25 and long >= 4 * wide and long >= 4 * off[c][on].min():
                found.append((c, on.astype(np.uint8), (long, wide)))
        return found

    def _faint(self, body):
        """Hairs hardly lighter than the ground, that go out from the animal. Light is read along lines of 25 px in 16 directions, and
        counts by how far it stands over both sides of the line."""
        (H, W), need = body.shape, max(FAINT, 12 * self.still)
        zone = cv2.dilate(cv2.resize(body, (W // Q, H // Q), interpolation=cv2.INTER_NEAREST), disc(50))
        line = np.zeros((H, W), np.uint8)
        flat = 1 - body
        for y in range(0, H, 512):
            for x in range(0, W, 512):
                z = np.s_[y // Q:(y + 512) // Q, x // Q:(x + 512) // Q]
                if not zone[z].any() or not flat[y:y + 512, x:x + 512].any():
                    continue
                c = np.s_[max(y - 24, 0):y + 536, max(x - 24, 0):x + 536]
                v = (_lines(np.minimum(self._over[c], 60)) > need) & (self._over[c] > need / 2)
                oy, ox = y - c[0].start, x - c[1].start
                line[y:y + 512, x:x + 512] = v[oy:oy + 512, ox:ox + 512]
        line &= flat
        off = cv2.distanceTransform(1 - body, cv2.DIST_L2, 5)
        k, lab, st, _ = comps(line)
        root = hits(lab, cv2.dilate(body, disc(3)), k) > 0
        found = []
        for i in np.flatnonzero(root & (st[:, 4] >= 60) & (st[:, 4] < 2e4)):
            if i == 0:
                continue
            x, y, w, h, _ = st[i]
            c = np.s_[y:y + h, x:x + w]
            on = lab[c] == i
            long, wide = measure(on)
            if long >= 25 and long >= 4 * wide and off[c][on].max() >= 12:
                found.append((c, on.astype(np.uint8), (long, wide)))
        return found

    # ---- what it is not sure of ----

    def _doubts(self, body, full, gaps, hairs, slow, faint):
        e, (H, W) = self._over, body.shape
        ring = cv2.dilate(body, disc(1)) & (1 - body)
        slow = ring & slow
        held = cv2.dilate(((e > LOW) & (body > 0)).astype(np.uint8), disc(3))
        guess = ring & (1 - held) if self.black else np.zeros_like(ring)
        found = []
        for m, kind, why in ((guess, 'black edge', 'the skin is as black as the ground here, and the edge goes from speck to speck'),
                             (slow, 'slow edge', 'the light fades slowly here: glow, blur or a dim edge')):
            small = cv2.dilate(m, disc(2))[::Q, ::Q]
            k, lab, st, _ = comps(cv2.dilate(small, disc(8)))
            n = np.bincount(lab.ravel(), small.ravel(), minlength=k)
            for i in np.flatnonzero(n[1:] >= 16) + 1:
                x, y, w, h, _ = st[i]
                on = (lab[y:y + h, x:x + w] == i) & (small[y:y + h, x:x + w] > 0)
                found.append(self._one(kind, on, (x, y), Q, why, None))
        for c, on, shut in gaps:
            why = 'a dark gap that the animal closes round: taken for black skin' if shut else 'a dark gap that the animal closes round: left as ground'
            found.append(self._one('gap', on > 0, (c[1].start, c[0].start), 1, why, shut))
        for c, on, (long, wide) in hairs:
            found.append(self._one('loose hair', on > 0, (c[1].start, c[0].start), 1,
                                   f'a line {long:.0f} px long that does not reach the animal: taken for a hair', True))
        for c, on, (long, _) in faint:
            if long >= 60:
                found.append(self._one('faint hair', on > 0, (c[1].start, c[0].start), 1,
                                       f'a line {long:.0f} px long that is hardly lighter than the ground: followed from the animal outwards', True))
        W, H = self.size
        return sorted((u for u in found if u.x < W and u.y < H), key=lambda u: -u.px)

    @staticmethod
    def _one(kind, on, at, step, why, inside):
        ys, xs = np.nonzero(on)
        j = np.argmin((ys - ys.mean()) ** 2 + (xs - xs.mean()) ** 2)
        h, w = on.shape
        u = Unsure(kind, int((xs[j] + at[0]) * step), int((ys[j] + at[1]) * step),
                   (int(at[0] * step), int(at[1] * step), int(w * step), int(h * step)), int(on.sum() * step * step), why, inside)
        u._on, u._step = on, step
        return u

    def write(self, folder):
        """Keep alpha.npy, body.npy and outline.json in a new folder, for a row of a finish. A program of a row takes them so:
        `np.load('alpha.npy')`, without the bench."""
        folder = pathlib.Path(folder)
        closed.refuse(folder)
        if folder.exists():
            raise FileExistsError(f'{folder} is there already. Name a new folder')
        folder.mkdir(parents=True)
        for name, a in (('alpha', self.alpha), ('body', self.body)):
            with closed.new(folder / f'{name}.npy') as part, open(part, 'xb') as f:
                np.save(f, a)
        with closed.new(folder / 'outline.json') as part:
            pathlib.Path(part).write_text(json.dumps({
                'from': self.said, 'size': self.size, 'mark': 'cut to black', 'black skin': self.black,
                'unsure': [{k: getattr(u, k) for k in ('name', 'x', 'y', 'box', 'px', 'why', 'inside')} for u in self.unsure]}, indent=1), 'utf-8')
        return folder

    def __repr__(self):
        n = len(self.unsure)
        text = [f'the outline of {self.said}, {self.size[0]} x {self.size[1]}: it covers {100 * self.body.mean():.1f} % of the picture'
                + (', and part of the skin is as black as the ground' if self.black else '')]
        text += [f'{n} place{"s" * (n != 1)} that it is not sure of' + (', the largest first:' if n else '')]
        text += [f'  {u}' for u in self.unsure[:25]] + ([f'  and {n - 25} more in .unsure'] if n > 25 else [])
        return '\n'.join(text + ['look at them: look(the picture, over=o.body, at=(x, y))' if n else
                                 'look at it all the same: look(the picture, over=o.body)'])


def measure(on):
    """Length and width of a thing, bent or not: its thickness from inside, and its area over that."""
    d = cv2.distanceTransform(np.pad(on.astype(np.uint8), 1), cv2.DIST_L2, 5)
    n = float(on.sum())
    ys, xs = np.nonzero(on)
    span = float(np.hypot(np.ptp(xs) + 1, np.ptp(ys) + 1))
    wide = max(2 * float(d.max()) - 1, 1)
    return max(span, n / wide / 1.3), max(wide, n / max(span, n / wide) if wide < 3 else wide)
