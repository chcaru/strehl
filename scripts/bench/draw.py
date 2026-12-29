"""Marks to pixels: a page as sRGB codes, and a PNG that knows how large it is. No call lives here."""
import math
import struct
import zlib

import cv2
import numpy as np

from . import faces
from .marks import Area, Image, Line, Sheet, Words

TILE = 256
STRIP = 1024                                        # rows of a page that are drawn at a time


class Lazy:
    """Dots that are made when somebody asks for them: `make(y0, y1, x0, x1)`. A page holds no picture whole, however many lie on it."""

    def __init__(self, shape, make):
        self.shape, self.ndim, self._make = tuple(shape), len(shape), make

    def __getitem__(self, at):
        ys, xs = at
        return self._make(ys.start, ys.stop, xs.start, xs.stop)


def whole(m):
    """A picture with all of its dots, for a writer that takes one at a time."""
    made = lambda a: a[0:a.shape[0], 0:a.shape[1]] if isinstance(a, Lazy) else a
    return m._replace(codes=made(m.codes), cover=made(m.cover))


def page(marks, size, k, ground, mine=None):
    """All marks, one over the other, as sRGB codes of 16 bits, [y, x, 3], at `k` pixels a mm."""
    w, h = (round(v * k) for v in size)
    out = np.empty((h, w, 3), np.uint16)
    for y, a in _strips(marks, w, h, k, ground, mine):
        out[y:y + len(a)] = codes(a)
    return out


def _strips(marks, w, h, k, ground, mine):
    """The rows of a page, some at a time. One that is pulled apart is drawn whole, so that each sheet is made once and let go."""
    step = max(h, 1) if any(isinstance(m, Sheet) for m in marks) else STRIP
    for y in range(0, h, step):
        yield y, _strip(marks, (w, min(step, h - y)), y, k, ground, mine)


def layer(marks, size, k, mine=None):
    """The marks alone, on nothing: (x, y, codes of 16 bits [h, w, red green blue cover]), cut to where they cover anything. The
    colour is the mark's own and not mixed with what lies under it."""
    w, h = (round(v * k) for v in size)
    strips, box = [], None
    for y, a in _strips(marks, w, h, k, (0, 0, 0, 0), mine):
        cover = a[..., 3]
        rows, columns = np.flatnonzero((cover > 0).any(1)), np.flatnonzero((cover > 0).any(0))
        if not len(rows):
            continue
        a[..., :3] /= np.maximum(cover, np.float32(1e-9))[..., None]
        here = y + int(rows[0]), y + int(rows[-1]) + 1, int(columns[0]), int(columns[-1]) + 1
        box = here if box is None else (box[0], here[1], min(box[2], here[2]), max(box[3], here[3]))
        strips.append((here, codes(a[here[0] - y:here[1] - y, here[2]:here[3]])))
    if box is None:
        return 0, 0, np.zeros((0, 0, 4), np.uint16)
    y0, y1, x0, x1 = box
    out = np.zeros((y1 - y0, x1 - x0, 4), np.uint16)
    while strips:
        (a, b, c, d), part = strips.pop()
        out[a - y0:b - y0, c - x0:d - x0] = part
    return x0, y0, out


def _turned(out, m, top, k, mine):
    """A sheet that is seen from the side. It is drawn flat, and then each dot of the drawing takes the mean of four places of it."""
    x, y, dots = layer(m.marks, m.size, k, mine)
    down, across = dots.shape[:2]
    if not down:
        return
    p, q, r, s, t, u = m.way
    ends = np.array([(p * i + q * j + r * k, s * i + t * j + u * k) for i in (x - 1, x + across + 1) for j in (y - 1, y + down + 1)])
    x0, y0 = np.maximum(np.floor(ends.min(0)).astype(int), (0, top))
    x1, y1 = np.minimum(np.ceil(ends.max(0)).astype(int), (out.shape[1], top + out.shape[0]))
    if x0 >= x1 or y0 >= y1:
        return
    back = np.linalg.inv(np.array([[p, q], [s, t]]))
    for v in range(y0, y1, TILE):
        for h in range(x0, x1, 4 * TILE):
            wide, high = int(min(4 * TILE, x1 - h)), int(min(TILE, y1 - v))
            # From the middle of half a dot of the drawing to the middle of a dot of the sheet.
            start = back @ (np.array([h + .25, v + .25]) - np.array([r, u]) * k) - (x, y) - .5
            far = np.array([start + back @ q for q in ((0, 0), (wide, 0), (0, high), (wide, high))])
            lo = np.maximum(np.floor(far.min(0)).astype(int) - 2, -1)          # what of the sheet these dots show, with an empty dot round it
            hi = np.minimum(np.ceil(far.max(0)).astype(int) + 3, (across + 1, down + 1))
            if (lo >= hi).any():
                continue
            a = np.zeros((hi[1] - lo[1], hi[0] - lo[0], 4), np.float32)
            (left, top_), (right, low) = np.maximum(lo, 0), np.minimum(hi, (across, down))
            a[top_ - lo[1]:low - lo[1], left - lo[0]:right - lo[0]] = dots[top_:low, left:right] / np.float32(65535)
            a[..., :3] *= a[..., 3:]
            start = start - lo
            fine = cv2.warpAffine(a, np.column_stack([back / 2, start]), (2 * wide, 2 * high), borderMode=cv2.BORDER_CONSTANT,
                                  flags=cv2.INTER_LINEAR | cv2.WARP_INVERSE_MAP)
            b = cv2.resize(fine, (wide, high), interpolation=cv2.INTER_AREA)
            here = out[v - top:v - top + high, h:h + wide]
            here *= 1 - b[..., 3:]
            here += b[..., :out.shape[2]]


def _strip(marks, size, top, k, ground, mine):
    """The rows of a page from `top` on, codes from 0 to 1. Marks are laid over in sRGB codes, as a browser and a reader of PDF
    do it, so that the three writers agree. With a fourth number in `ground` they lie on nothing: it is how much they cover, and the
    colours are weighed with it."""
    w, h = size
    out = np.empty((h, w, len(ground)), np.float32)
    out[:] = ground
    _draw(out, marks, top, k, mine)
    return out


def _straight(out, m, top, k, mine):
    """A sheet that lies straight, a whole number of dots from the edge: its rows are drawn as those of a page are, so no dot of it is another."""
    x, y = round(m.way[2] * k), round(m.way[5] * k) - top
    w, h = (round(v * k) for v in m.size)
    for a in range(0, h, STRIP):
        if y + a >= 0 and x >= 0:
            _draw(out[y + a:y + min(a + STRIP, h), x:x + w], m.marks, a, k, mine)


def _draw(out, marks, top, k, mine):
    h, w = out.shape[:2]
    size, down = (w, h), np.array([0, top])
    for m in marks:
        if isinstance(m, Image):
            _over(out, m.codes, round(m.box[0] * k), round(m.box[1] * k) - top, m.cover, m.strength)
        elif isinstance(m, Line):
            y = m.points[:, 1] * k - top
            if y.max() + m.width * k + 2 > 0 and y.min() - m.width * k - 2 < h:
                for x, y, cover in _stroke(m.points * k - down, m.width * k, m.dash and [v * k for v in m.dash], size):
                    _over(out, m.rgb, x, y, cover, m.strength)
        elif isinstance(m, Area):
            for x, y, cover in filled(m.points * k - down, size):
                _over(out, m.rgb, x, y, cover, m.strength)
        elif isinstance(m, Words):
            for x, y, cover in _typed(m, k, faces.face(m.face, mine), down, size):
                _over(out, m.rgb, x, y, cover, m.strength)
        elif isinstance(m, Sheet):
            (_straight if (*m.way[:2], *m.way[3:5]) == (1, 0, 0, 1) else _turned)(out, m, top, k, mine)


def _typed(m, k, f, down, size):
    """A line of type as (x, y, cover), a few letters at a time, large ones one by one. What is not on this strip is not drawn."""
    px, c, s = m.size * faces.PT * k, math.cos(math.radians(m.turn)), math.sin(math.radians(m.turn))
    letters, many = [one for one in m.line if one[0] != ' '], max(1, min(16, int(300 / px)))
    for part in (letters[i:i + many] for i in range(0, len(letters), many)):
        first, last = part[0][1], part[-1][1]
        ends = np.array([(m.at[0] + a * c, m.at[1] + a * s) for a in (first, last)]) * k - down
        if (ends.max(0) < -2 * px).any() or (ends.min(0) > np.array(size) + 2 * px).any():
            continue
        x, y = np.floor(ends[0]).astype(int)
        cover, (dx, dy) = faces.light([(letter, a - first) for letter, a in part], m.size, f, k, m.turn, ends[0] - (x, y))
        if cover is not None:
            yield x + dx, y + dy, cover


def _over(out, a, x, y, cover, strength=1.0):
    """Lay `a`, a colour or the codes of a picture, on at x, y; what hangs over the edge is cut before it costs anything."""
    picture = np.ndim(a) == 3
    h, w = a.shape[:2] if picture else cover.shape
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, out.shape[1]), min(y + h, out.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    here, inside = out[y0:y1, x0:x1], np.s_[y0 - y:y1 - y, x0 - x:x1 - x]
    a = a[inside] / np.float32(65535) if picture else np.float32(a)
    if out.shape[2] == 4:
        a = np.concatenate([a, np.ones((*a.shape[:-1], 1), np.float32)], -1)
    if cover is None and strength == 1:
        here[:] = a
        return
    if cover is not None:
        c = cover[inside]
        strength = (c * np.float32(strength / 255 if c.dtype == np.uint8 else strength))[..., None]
    here += (a - here) * np.float32(strength)


def _stroke(p, wide, dash, size):
    """A line with round ends and joints, as tiles (x, y, cover). A pixel of it is covered once, however often it turns."""
    pieces = dashes(p, dash) if dash else [p]
    tiles, r = {}, max(wide, 1) / 2 + .5
    for q in pieces:
        for a, b in zip(q[:-1], q[1:]):
            a, b = _near(a, b, size)
            if a is None:
                continue
            n = max(1, math.ceil(np.hypot(*(b - a)) / TILE))
            for i in range(n):
                u, v = a + (b - a) * i / n, a + (b - a) * (i + 1) / n
                lo, hi = np.floor((np.minimum(u, v) - r) / TILE).astype(int), np.floor((np.maximum(u, v) + r) / TILE).astype(int)
                for ty in range(max(lo[1], 0), min(hi[1], (size[1] - 1) // TILE) + 1):
                    for tx in range(max(lo[0], 0), min(hi[0], (size[0] - 1) // TILE) + 1):
                        x = np.arange(TILE, dtype=np.float32) + tx * TILE + .5 - np.float32(u[0])
                        y = (np.arange(TILE, dtype=np.float32) + ty * TILE + .5 - np.float32(u[1]))[:, None]
                        dx, dy = (v - u).astype(np.float32)
                        along = np.clip((x * dx + y * dy) / max(dx * dx + dy * dy, 1e-9), 0, 1)
                        far = np.sqrt((x - along * dx) ** 2 + (y - along * dy) ** 2)
                        cover = np.clip(r - far, 0, 1) * min(1.0, np.float32(wide))
                        old = tiles.get((tx, ty))
                        tiles[tx, ty] = cover if old is None else np.maximum(old, cover)
    return [(tx * TILE, ty * TILE, c) for (tx, ty), c in tiles.items()]


def _near(a, b, size, far=4096):
    """The part of a line that comes near the page, or None, None. One that stays near it is left as it is, to the last bit."""
    lo, hi = np.array([-far, -far]), np.array(size) + far
    if (a >= lo).all() and (b >= lo).all() and (a <= hi).all() and (b <= hi).all():
        return a, b
    t0, t1, d = 0.0, 1.0, b - a
    for k in (0, 1):
        if d[k] == 0:
            if not lo[k] <= a[k] <= hi[k]:
                return None, None
            continue
        u, v = sorted(((lo[k] - a[k]) / d[k], (hi[k] - a[k]) / d[k]))
        t0, t1 = max(t0, u), min(t1, v)
    return (a + t0 * d, a + t1 * d) if t0 < t1 else (None, None)


def dashes(p, dash):
    """The parts of a line that are drawn, `dash` long with a gap after each."""
    out, now, left, drawn = [], [p[0]], dash[0], True
    for a, b in zip(p[:-1], p[1:]):
        length = float(np.hypot(*(b - a)))
        gone = 0.0
        while length - gone > left:
            gone += left
            here = a + (b - a) * gone / length
            if drawn:
                out.append(np.array([*now, here]))
            drawn = not drawn
            now, left = [here], dash[0] if drawn else dash[1 % len(dash)]
        left -= length - gone
        now.append(b)
    if drawn and len(now) > 1:
        out.append(np.array(now))
    return out


def filled(p, size):
    """A closed shape as strips (x, y, cover); where it lies over itself it is open, as in the other writers. Each line of
    dots is cut eight times, and each cut covers its dots to the exact part."""
    w, h = size
    q = np.roll(p, -1, 0)
    top, end = max(math.floor(p[:, 1].min()), 0), min(math.ceil(p[:, 1].max()), h)
    left, wide = max(math.floor(p[:, 0].min()), 0), min(math.ceil(p[:, 0].max()), w)
    if left >= wide:
        return
    for y in range(top, end, TILE):
        n = min(TILE, end - y)
        rows, xs = [], []
        for (x0, y0), (x1, y1) in zip(p, q):
            if y0 == y1:
                continue
            lo, hi = sorted(((y0 - y) * 8, (y1 - y) * 8))
            r = np.arange(max(0, math.ceil(lo - .5)), min(n * 8, math.ceil(hi - .5)))
            rows.append(r)
            xs.append(x0 + (x1 - x0) * ((r + .5) / 8 + y - y0) / (y1 - y0))
        r, x = np.concatenate(rows or [np.zeros(0, int)]), np.concatenate(xs or [np.zeros(0)])
        if not len(r):
            continue
        order = np.lexsort((x, r))                  # in each cut: in, out, in, out
        r, x = r[order] // 8, np.clip(x[order], left, wide) - left
        sign = np.where(np.arange(len(x)) % 2 == 0, 1.0, -1.0) / 8
        i, part = np.floor(x).astype(int), x % 1
        cover = np.zeros((n, wide - left + 2))
        np.add.at(cover, (r, i), sign * (1 - part))
        np.add.at(cover, (r, i + 1), sign * part)
        yield left, y, np.cumsum(cover, 1)[:, :-2].astype(np.float32)


def shrunk(a, rect, w, h, part=None):
    """A place of a picture, `rect` in its pixels, as w x h dots, sRGB codes of 16 bits: each has the average light of what lies under it. What
    lies outside the picture is black. Larger than it is, it is drawn with a smooth curve between its pixels. `part`, (y0, y1, x0, x1),
    is all that is made of it."""
    from .look import _curve, _light
    x, y, cw, ch = rect
    H, W = a.shape[:2]
    y0, y1, x0, x1 = part or (0, h, 0, w)
    out = np.zeros((y1 - y0, x1 - x0, 3), np.uint16)
    if cw / w < 1 or ch / h < 1:
        xs = (np.arange(x0, x1) + .5) * cw / w + x - .5
        left, right = max(0, int(xs[0]) - 4), min(W, int(xs[-1]) + 6)
        for j in range(y0, y1, 256):
            ys = (np.arange(j, min(j + 256, y1)) + .5) * ch / h + y - .5
            top, end = max(0, int(ys[0]) - 4), min(H, int(ys[-1]) + 6)
            if top >= end or left >= right:
                continue
            mx, my = np.meshgrid((xs - left).astype(np.float32), (ys - top).astype(np.float32))
            lit = cv2.remap(_light(np.ascontiguousarray(a[top:end, left:right])), mx, my, cv2.INTER_CUBIC, borderMode=cv2.BORDER_CONSTANT)
            out[j - y0:j - y0 + 256] = codes(_curve(lit))
        return out
    edge = np.clip(np.arange(x0, x1 + 1) * cw / w + x, 0, W)
    first = min(int(edge[0]), W - 1)
    last = max(first + 1, min(W, math.ceil(edge[-1])))
    left = np.minimum((edge - first).astype(int), last - first - 1)
    share_x = (edge - first - left)[:, None]
    under = cw / w * ch / h
    for j in range(y0, y1):
        top, end = y + j * ch / h, y + (j + 1) * ch / h
        r0, r1 = max(0, math.floor(top)), min(H, math.ceil(end))
        if r0 >= r1:
            continue
        rows = np.arange(r0, r1)
        share = np.minimum(rows + 1, end) - np.maximum(rows, top)
        line = np.tensordot(share.astype(np.float32), _light(np.ascontiguousarray(a[r0:r1, first:last])), 1)
        total = np.concatenate([np.zeros((1, 3)), np.cumsum(line, 0, dtype=np.float64)])
        at = total[left] + share_x * line[left]
        out[j - y0] = codes(_curve(((at[1:] - at[:-1]) / under).astype(np.float32)))
    return out


def codes(a, bits=16):
    most = 2 ** bits - 1
    out = np.empty(a.shape, np.uint16 if bits == 16 else np.uint8)
    for i in range(0, len(a), 512):
        out[i:i + 512] = np.round(np.clip(a[i:i + 512], 0, 1) * most)
    return out


def png(file, a, k):
    """Codes as a PNG that says sRGB, and `k` pixels a mm: a program that prints it gets the page's size. `a` is used up."""
    data = memoryview(cv2.imencode('.png', cv2.cvtColor(a, cv2.COLOR_RGB2BGR, a))[1])
    chunk = lambda kind, what: struct.pack('>I', len(what)) + kind + what + struct.pack('>I', zlib.crc32(kind + what))
    dots = round(k * 1000)
    with open(file, 'wb') as out:
        for part in (data[:33], chunk(b'sRGB', b'\0'), chunk(b'pHYs', struct.pack('>IIB', dots, dots, 1)), data[33:]):
            out.write(part)
