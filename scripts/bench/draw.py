"""Marks to pixels: a page as sRGB codes, and a PNG that knows how large it is. No call lives here."""
import math
import struct
import zlib

import cv2
import numpy as np

from . import faces
from .marks import Area, Image, Line, Words

TILE = 256


def page(marks, size, k, ground, mine=None):
    """All marks, one over the other, as codes from 0 to 1, [y, x, 3], at `k` pixels a mm. Laid over in sRGB codes, as a
    browser and a reader of PDF do it, so that the three writers agree."""
    w, h = (round(v * k) for v in size)
    out = np.empty((h, w, 3), np.float32)
    out[:] = ground
    for m in marks:
        if isinstance(m, Image):
            x, y = round(m.box[0] * k), round(m.box[1] * k)
            a = m.codes.astype(np.float32) / 65535
            _over(out, a, x, y, None if m.cover is None and m.strength == 1 else
                  (np.float32(1) if m.cover is None else m.cover.astype(np.float32)) * np.float32(m.strength))
        elif isinstance(m, Line):
            for x, y, cover in _stroke(m.points * k, m.width * k, m.dash and [v * k for v in m.dash], (w, h)):
                _over(out, np.float32(m.rgb), x, y, cover * np.float32(m.strength))
        elif isinstance(m, Area):
            for x, y, cover in filled(m.points * k, (w, h)):
                _over(out, np.float32(m.rgb), x, y, cover * np.float32(m.strength))
        elif isinstance(m, Words) and m.line:
            x, y = m.at[0] * k, m.at[1] * k
            cover, (dx, dy) = faces.light(m.line, m.size, faces.face(m.face, mine), k, m.turn)
            fx, fy = x - math.floor(x), y - math.floor(y)
            shift = np.float32([[1, 0, fx], [0, 1, fy]])
            cover = cv2.warpAffine(cover, shift, (cover.shape[1] + 1, cover.shape[0] + 1), flags=cv2.INTER_LINEAR) if fx or fy else cover
            _over(out, np.float32(m.rgb), math.floor(x) + dx, math.floor(y) + dy, cover * np.float32(m.strength))
    return out


def _over(out, a, x, y, cover):
    """Lay `a` (a colour, or codes) on at x, y; what hangs over the edge is cut."""
    h, w = a.shape[:2] if a.ndim == 3 else cover.shape[:2]
    x0, y0, x1, y1 = max(x, 0), max(y, 0), min(x + w, out.shape[1]), min(y + h, out.shape[0])
    if x0 >= x1 or y0 >= y1:
        return
    here = out[y0:y1, x0:x1]
    a = a[y0 - y:y1 - y, x0 - x:x1 - x] if a.ndim == 3 else a
    if cover is None:
        here[:] = a
        return
    c = cover[y0 - y:y1 - y, x0 - x:x1 - x, None] if cover.ndim == 2 else cover
    here += (a - here) * c


def _stroke(p, wide, dash, size):
    """A line with round ends and joints, as tiles (x, y, cover). A pixel of it is covered once, however often it turns."""
    pieces = dashes(p, dash) if dash else [p]
    tiles, r = {}, max(wide, 1) / 2 + .5
    for q in pieces:
        for a, b in zip(q[:-1], q[1:]):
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


def shrunk(a, rect, w, h):
    """A place of a picture, `rect` in its pixels, as w x h pixels of light: each the average of what lies under it. What
    lies outside the picture is black. Larger than it is, it is drawn with a smooth curve between its pixels."""
    from .look import _curve, _light
    x, y, cw, ch = rect
    H, W = a.shape[:2]
    out = np.zeros((h, w, 3), np.float32)
    if cw / w < 1 or ch / h < 1:
        for j in range(0, h, 256):
            ys = (np.arange(j, min(j + 256, h)) + .5) * ch / h + y - .5
            y0, y1 = max(0, int(ys[0]) - 4), min(H, int(ys[-1]) + 6)
            if y0 >= y1:
                continue
            x0, x1 = max(0, int(x) - 4), min(W, int(x + cw) + 6)
            xs = (np.arange(w) + .5) * cw / w + x - .5
            mx, my = np.meshgrid((xs - x0).astype(np.float32), (ys - y0).astype(np.float32))
            out[j:j + 256] = cv2.remap(_light(np.ascontiguousarray(a[y0:y1, x0:x1])), mx, my, cv2.INTER_CUBIC,
                                       borderMode=cv2.BORDER_CONSTANT)
        return _curve(out).astype(np.float32)
    edge = np.clip(np.arange(w + 1) * cw / w + x, 0, W)
    x0, x1 = int(edge[0]), max(int(edge[0]) + 1, min(W, math.ceil(edge[-1])))
    left = np.minimum((edge - x0).astype(int), x1 - x0 - 1)
    part = (edge - x0 - left)[:, None]
    under = cw / w * ch / h
    for j in range(h):
        top, end = y + j * ch / h, y + (j + 1) * ch / h
        r0, r1 = max(0, math.floor(top)), min(H, math.ceil(end))
        if r0 >= r1:
            continue
        rows = np.arange(r0, r1)
        share = np.minimum(rows + 1, end) - np.maximum(rows, top)
        line = np.tensordot(share.astype(np.float32), _light(np.ascontiguousarray(a[r0:r1, x0:x1])), 1)
        total = np.concatenate([np.zeros((1, 3)), np.cumsum(line, 0, dtype=np.float64)])
        at = total[left] + part * line[left]
        out[j] = (at[1:] - at[:-1]) / under
    return _curve(out).astype(np.float32)


def codes(a, bits=16):
    most = 2 ** bits - 1
    out = np.empty(a.shape, np.uint16 if bits == 16 else np.uint8)
    for i in range(0, len(a), 512):
        out[i:i + 512] = np.round(np.clip(a[i:i + 512], 0, 1) * most)
    return out


def png(file, a, k):
    """Codes as a PNG that says sRGB, and `k` pixels a mm: a program that prints it gets the page's size."""
    done, data = cv2.imencode('.png', a[..., ::-1])
    data = data.tobytes()
    chunk = lambda kind, what: struct.pack('>I', len(what)) + kind + what + struct.pack('>I', zlib.crc32(kind + what))
    dots = round(k * 1000)
    file.write_bytes(data[:33] + chunk(b'sRGB', b'\0') + chunk(b'pHYs', struct.pack('>IIB', dots, dots, 1)) + data[33:])
