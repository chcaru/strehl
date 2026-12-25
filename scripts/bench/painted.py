"""A painted answer as text that a chat cannot spoil without being found out, and back into a mask. No call lives here.

What travels is the path of the finger, not a picture: for each stroke the brush, paint or rub, and the points, in pixels of
the photograph's frame. page.html holds the same packing in its own script; a test holds the two together.

    PAINTED
    2K0F7 91GHA ...          five signs a group, 32 signs: figures and capitals without I, L, O and U
    END OF PAINTING

Bytes, before the signs: a form (1), the offer's own mark (4), the letter that was taken, width, height, the strokes, each with
the version it was made on, and a check sum (CRC-32) over all of that. Form 1, of the first pages, had no version at a stroke. Blanks, new lines, small letters and any punctuation mean nothing. One sign that is wrong, lost
or moved breaks the sum: then it is damaged, and no mask is made. A radius is a rung of a ladder, 2 ** (k / 4) pixels; a point
lies on a grid of 1/64 of the radius, and is left out where the line runs within 1/80 of the radius without it.
"""
import re
import zlib

import numpy as np

SIGNS = '0123456789ABCDEFGHJKMNPQRSTVWXYZ'
BEGIN, END = 'PAINTED', 'END OF PAINTING'
FORM, GRID, SLACK = 2, 64, 80
LEAST = 16                                      # signs of the shortest text there can be, about


class Damaged(ValueError):
    """The text of a painting that is not as it was sent."""


class Stroke(tuple):
    """(rub, k, points), and `on`: the letter of the version that lay under the finger."""

    def __new__(cls, rub, k, points, on):
        self = super().__new__(cls, (rub, k, points))
        self.on = on
        return self


def radius(k):
    return 2 ** (k / 4)


def _varint(n):
    out = bytearray()
    while n > 127:
        out.append(n & 127 | 128)
        n >>= 7
    return bytes(out + bytes([n]))


def _signed(n):
    return _varint(2 * n if n >= 0 else -2 * n - 1)


def thinned(points, slack):
    """The points without which the line would move by more than `slack`."""
    p = np.asarray(points, float)
    keep, todo = {0, len(p) - 1}, [(0, len(p) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        d = [_far(q, p[a], p[b]) for q in p[a + 1:b]]
        k = int(np.argmax(d))
        if d[k] > slack:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    return p[sorted(keep)]


def _far(q, a, b):
    ab = b - a
    t = min(max(float((q - a) @ ab) / max(float(ab @ ab), 1e-12), 0), 1)
    return float(np.hypot(*(q - a - t * ab)))


def pack(strokes, mark, letter, size):
    """The text of strokes [(rub, k, [(x, y), ...])]. The page does this; here it serves the tests."""
    out = bytes([FORM]) + bytes.fromhex(mark) + bytes([ord(letter)]) + _varint(size[0]) + _varint(size[1]) + _varint(len(strokes))
    for stroke in strokes:
        rub, k, points = stroke
        r = radius(k)
        q = np.floor(thinned(points, r / SLACK) * GRID / r + .5).astype(int)
        out += _varint(2 * k + bool(rub)) + _varint(ord(getattr(stroke, 'on', letter)) - 65) + _varint(len(q))
        for x, y in np.diff(q, axis=0, prepend=np.zeros((1, 2), int)):
            out += _signed(int(x)) + _signed(int(y))
    out += zlib.crc32(out).to_bytes(4, 'big')
    bits = ''.join(f'{b:08b}' for b in out)
    bits += '0' * (-len(bits) % 5)
    signs = ''.join(SIGNS[int(bits[i:i + 5], 2)] for i in range(0, len(bits), 5))
    groups = [signs[i:i + 5] for i in range(0, len(signs), 5)]
    return '\n'.join([BEGIN, *(' '.join(groups[i:i + 6]) for i in range(0, len(groups), 6)), END])


# The two marks, with whatever a chat puts between their letters.
_FIRST, _LAST = (r'[\W_]*'.join(mark.replace(' ', '')) for mark in (BEGIN, END))


def found(text):
    """The signs of a painting in a text, None where there is none; Damaged where there was one and it is cut."""
    for m in re.finditer(f'{_FIRST}((?:(?!{_FIRST}).)*?){_LAST}', text, re.S | re.I):
        signs = re.sub(r'[\W_]', '', m[1])
        if len(signs) >= LEAST:
            return signs.upper()
    # Without both of its marks: is it a painting all the same? Groups of five signs, figures among them.
    rest = re.sub(r'[\W_]+', ' ', text)
    groups = [g for g in re.findall(r'\b[0-9A-HJKMNP-TV-Z]{5}\b', rest) if re.search(r'\d', g)]
    solid = re.search(r'(?=[A-Za-z]*\d)[0-9A-HJKMNP-TV-Za-hjkmnp-tv-z]{24,}', re.sub(r'[\W_]', '', text))
    alone = re.search(rf'^[^\w\n]*{BEGIN}[^\w\n]*$', text, re.M)
    if alone or len(groups) >= 3 or solid and re.search(f'{_FIRST}|{_LAST}', text, re.I):
        raise Damaged('a painting is in this text, and its first or its last line is gone')
    return None


def unpack(text, mark=None, size=None):
    """(letter, strokes) of a text as a chat gave it back; None where nothing was painted. Damaged where it was changed.
    LookupError where it belongs to another offer."""
    signs = found(text)
    if signs is None:
        return None
    if set(signs) - set(SIGNS):
        raise Damaged('signs are in the painting that it never has')
    value = ''.join(f'{SIGNS.index(s):05b}' for s in signs)
    spare = len(value) % 8
    data = bytes(int(value[i:i + 8], 2) for i in range(0, len(value) - spare, 8))
    if spare > 4 or '1' in value[len(value) - spare:] or len(data) < 12 or \
            zlib.crc32(data[:-4]) != int.from_bytes(data[-4:], 'big') or data[0] not in (1, FORM):
        raise Damaged('its check sum is not that of what was sent')
    if mark and data[1:5].hex() != mark:
        raise LookupError('this painting belongs to another offer')
    at, body = 6, data[:-4]

    def number():
        nonlocal at
        n = shift = 0
        while True:
            b = body[at]
            at += 1
            n |= (b & 127) << shift
            if b < 128:
                return n
            shift += 7

    def signed():
        n = number()
        return n // 2 if n % 2 == 0 else -(n + 1) // 2
    wide, high = number(), number()
    if size and (wide, high) != tuple(size):
        raise LookupError(f'this painting lies on {wide} x {high} pixels, and the frame of the offer is {size[0]} x {size[1]}')
    strokes = []
    for _ in range(number()):
        head, on, many = number(), chr(65 + number()) if data[0] > 1 else chr(data[5]), number()
        k, x, y, points = head // 2, 0, 0, []
        for _ in range(many):
            x, y = x + signed(), y + signed()
            points.append((x * radius(k) / GRID, y * radius(k) / GRID))
        strokes.append(Stroke(bool(head % 2), k, points, on))
    return chr(data[5]), strokes


def drawn(strokes, size, address=None):
    """The mask of strokes on a picture of `size` (width, height), 0 to 1, float32. A round brush, soft over one pixel.
    `address`: turns a point of the frame into one of the picture."""
    w, h = size
    out = np.zeros((h, w), np.float32)
    for rub, k, points in strokes:
        r = radius(k)
        p = np.array([address(*q) for q in points] if address else points, float).reshape(-1, 2)
        if not len(p):
            continue
        ends = p if len(p) > 1 else np.repeat(p, 2, 0)
        x0, y0 = (max(int(v), 0) for v in np.floor(ends.min(0) - r - 1))
        x1, y1 = (min(int(v), n) for v, n in zip(np.ceil(ends.max(0) + r + 2), size))
        if x0 >= x1 or y0 >= y1:
            continue
        one = np.zeros((y1 - y0, x1 - x0), np.float32)          # one stroke crosses itself without a seam
        for a, b in zip(ends[:-1], ends[1:]):
            lo, hi = np.minimum(a, b) - r - 1, np.maximum(a, b) + r + 2
            bx0, by0 = max(int(lo[0]), x0), max(int(lo[1]), y0)
            bx1, by1 = min(int(np.ceil(hi[0])), x1), min(int(np.ceil(hi[1])), y1)
            if bx0 >= bx1 or by0 >= by1:
                continue
            xs = np.arange(bx0, bx1, dtype=np.float32) + .5 - a[0]          # pixel i covers i to i + 1
            ys = (np.arange(by0, by1, dtype=np.float32) + .5 - a[1])[:, None]
            dx, dy = b - a
            t = np.clip((xs * dx + ys * dy) / max(dx * dx + dy * dy, 1e-12), 0, 1)
            cover = np.clip(r + .5 - np.hypot(xs - t * dx, ys - t * dy), 0, 1)
            box = one[by0 - y0:by1 - y0, bx0 - x0:bx1 - x0]
            np.maximum(box, cover, out=box)
        part = out[y0:y1, x0:x1]
        part[...] = np.minimum(part, 1 - one) if rub else np.maximum(part, one)
    return out


def apart(a, b):
    """How far mask `b` is from the painted mask `a`, as a share of what was painted."""
    return float(np.abs(a - b).sum(dtype=np.float64) / max(a.sum(dtype=np.float64), 1e-9))
