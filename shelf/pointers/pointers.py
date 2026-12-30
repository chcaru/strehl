"""Hairlines from the parts of an animal to their names, which stand in a margin of their own. No line crosses another.

    got = pointers(light, names=[('eye', x, y), ('wing case', x2, y2)])
    got['light'], got['marks'], got['inside']      # a wider picture; what is drawn; where the picture itself lies in it

From compose.py of the Cyphogastra's plate. Names go to the nearer side, and two lines that would cross change their names' places until
none does. On a page with sources and faces, use compose(S, name) of the bench.
"""
import numpy as np


def _cross(a, b, c, d):
    turn = lambda p, q, r: (q[0] - p[0]) * (r[1] - p[1]) - (q[1] - p[1]) * (r[0] - p[0])
    return turn(a, b, c) * turn(a, b, d) < 0 and turn(c, d, a) * turn(c, d, b) < 0


def pointers(light, names, size=None, line=1.5, ink=.8):
    """`names`: (name, x, y) each, the place in pixels of this picture. `size`: of the type, px. `line`: px. `ink`: its light, as a share of
    the bright parts."""
    from PIL import Image, ImageDraw, ImageFont
    light = np.asarray(light, np.float32)
    h, w = light.shape[:2]
    names = [(str(n), float(x), float(y)) for n, x, y in names]
    if not names:
        return {'light': light.copy(), 'nothing': 'no name was given: names=[("eye", x, y), ...]'}
    if out := [n for n, x, y in names if not (0 <= x < w and 0 <= y < h)]:
        raise ValueError(f'{out[0]!r} points outside of the picture, which is {w} x {h} px')
    size = int(size or max(h // 36, 12))
    face = ImageFont.load_default(size)
    pen = ImageDraw.Draw(Image.new('L', (4, 4)))
    side = int(max(pen.textlength(n, font=face) for n, *_ in names)) + 3 * size
    lines, places = [], {}
    order = sorted(names, key=lambda n: n[1])
    left = [n for n in order if n[1] < w / 2]
    right = [n for n in order if n[1] >= w / 2]
    room = max(h // int(1.5 * size), 1)
    if len(names) > 2 * room:
        raise ValueError(f'{len(names)} names do not fit beside {h} px: {2 * room} at most in this size of type')
    while len(left) > room:
        right.insert(0, left.pop())
    while len(right) > room:
        left.append(right.pop(0))
    for some, x in ((left, side - size // 2), (right, side + w + size // 2)):
        some.sort(key=lambda n: n[2])
        gap = 1.5 * size
        ys = []
        for _, _, y in some:                                          # as near its part as the names above allow
            ys.append(max(y, ys[-1] + gap if ys else size))
        over = max((ys[-1] if ys else 0) - (h - size), 0)
        for k in reversed(range(len(ys))):
            ys[k] = min(ys[k] - (over if k == len(ys) - 1 else 0), ys[k + 1] - gap if k + 1 < len(ys) else h)
        ends = [(x, y) for y in ys]
        tips = [(side + a, b) for _, a, b in some]
        for _ in range(len(some) ** 2 + 1):                           # each change makes both lines together shorter, so it ends
            hit = next(((i, j) for i in range(len(some)) for j in range(i) if _cross(ends[i], tips[i], ends[j], tips[j])), None)
            if hit is None:
                break
            i, j = hit
            ends[i], ends[j] = ends[j], ends[i]
        for (name, _, _), end, tip in zip(some, ends, tips):
            places[name] = end
            lines.append((end, tip))
    k = 4                                                             # drawn four times as large, and made small: a soft line
    im = Image.new('L', ((w + 2 * side) * k, h * k), 0)
    pen = ImageDraw.Draw(im)
    for end, tip in lines:
        pen.line([tuple(v * k for v in end), tuple(v * k for v in tip)], fill=255, width=max(int(round(line * k)), 1))
        pen.ellipse([(tip[0] - 1.5 * line) * k, (tip[1] - 1.5 * line) * k, (tip[0] + 1.5 * line) * k, (tip[1] + 1.5 * line) * k], fill=255)
    big = ImageFont.load_default(size * k)
    for name, (x, y) in places.items():
        pen.text(((x - 4) * k if x < side else (x + 4) * k, y * k), name, fill=255, font=big, anchor='rm' if x < side else 'lm')
    marks = np.asarray(im.reduce(k), np.float32) / 255
    out = np.zeros((h, w + 2 * side, 3), np.float32)
    out[:, side:side + w] = light
    to = ink * max(float(np.percentile(light, 99)), 1e-6)
    out = np.where(marks[..., None] > 0, out + (to - out) * marks[..., None], out).astype(np.float32)
    return {'light': out, 'marks': marks, 'inside': [side, 0, side + w, h], 'crossings': sum(_cross(*lines[i], *lines[j]) for i in range(len(lines)) for j in range(i)),
            'names at': {n: [round(x), round(y)] for n, (x, y) in places.items()}}


def small():
    """With 3 and with 12 names no line crosses another, no name lies on the picture, and what is not drawn on stays."""
    rng = np.random.default_rng(2)
    light = rng.uniform(.01, .1, (400, 500, 3)).astype(np.float32)
    for many in (3, 12):
        for _ in range(5):
            names = [(f'part number {k}', *(float(v) for v in rng.uniform((5, 5), (500 - 5, 400 - 5)))) for k in range(many)]
            got = pointers(light, names)
            x0, _, x1, _ = got['inside']
            assert got['crossings'] == 0
            assert len(got['names at']) == many and all(x < x0 or x > x1 for x, _ in got['names at'].values())
            inner, m = got['light'][:, x0:x1], got['marks'][:, x0:x1]
            assert (inner[m == 0] == light[m == 0]).all() and m.mean() < .1
            assert all(got['marks'][int(y), x0 + int(x)] > .3 for _, x, y in names)       # each line ends at its part


def harm():
    """A line runs over whatever lies between a part and the nearer side: a leg's name crosses the wing case."""
    light = np.full((400, 500, 3), .05, np.float32)
    got = pointers(light, [('hidden leg', 240, 200)])
    assert (got['marks'][:, got['inside'][0]:got['inside'][2]] > 0).any(0).sum() > 200
