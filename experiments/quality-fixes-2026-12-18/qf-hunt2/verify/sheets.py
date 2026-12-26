"""Step 3: two sheets for the owner's phone, 1,224 px wide, and the crop rows of the finds that stood.   python sheets.py owner | rows"""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
import textwrap
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2
from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).resolve().parent
F = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/segoeui%s.ttf' % ('b' if b else ''), n)
g = lambda s, x, y, w, h: np.array(mat.final(s, x - w // 2 - mat.frame(s)[0], y - h // 2 - mat.frame(s)[1], w, h) >> 8).astype('u1')
lin = lambda s, x, y, w, h, st: mat.show(mat.linear(s, x - w // 2, y - h // 2, w, h), st)


def shot(s, x, y, w, h, st, k=None):
    return mat.show(mat.shot(s, mat.sharp(s, x, y) if k is None else k, x - w // 2, y - h // 2, w, h), st)


def seen(s, x, y, w, h):
    X, Y = mat.corner(s); return np.array(mat.seen(s)[y - h // 2 - Y:y - h // 2 - Y + h, x - w // 2 - X:x - w // 2 - X + w])


def mark(a, marks, z):
    im = Image.fromarray(a); d = ImageDraw.Draw(im)
    for m in marks:
        if m[0] == 'ring':
            _, x, y, rx, ry = m; d.ellipse([z * (x - rx), z * (y - ry), z * (x + rx), z * (y + ry)], outline=(255, 235, 60), width=4)
        else:
            _, x, y = m; x, y = z * x, z * y; d.line([x - 70, y, x - 8, y], fill=(255, 235, 60), width=5); d.polygon([(x, y), (x - 22, y - 12), (x - 22, y + 12)], fill=(255, 235, 60))
    return np.array(im)


def sheet(path, title, lead, rows, foot):
    W, P = 1224, 12; parts = []
    def text(t, n, b=False, c=(240, 240, 240), per=None):
        f = F(n, b); lines = []; per = W - 2 * P - 8
        for para in t.split('\n'):
            cur = ''
            for w in para.split():
                if f.getlength((cur + ' ' + w).strip()) > per: lines.append(cur); cur = w
                else: cur = (cur + ' ' + w).strip()
            lines.append(cur)
        h = int(n * 1.32); im = Image.new('RGB', (W, h * len(lines) + 14), (24, 24, 26)); d = ImageDraw.Draw(im)
        for i, l in enumerate(lines): d.text((P + 4, 4 + i * h), l, font=f, fill=c)
        parts.append(np.array(im))
    text(title, 54, True); text(lead, 34, c=(205, 205, 205))
    for t, sub, cells, names in rows:
        parts.append(np.full((26, W, 3), 24, 'u1')); parts.append(np.full((3, W, 3), 90, 'u1')); text(t, 42, True, (255, 235, 140)); text(sub, 34)
        n = len(cells); c = (W - 2 * P - (n - 1) * P) // n; im = Image.new('RGB', (W, 46), (24, 24, 26)); d = ImageDraw.Draw(im)
        for i, q in enumerate(names): d.text((P + i * (c + P), 2), q, font=F(31), fill=(170, 215, 255))
        parts.append(np.array(im)); band = np.full((cells[0].shape[0], W, 3), 24, 'u1')
        for i, a in enumerate(cells): band[:, P + i * (c + P):P + i * (c + P) + a.shape[1]] = a
        parts.append(band)
    parts.append(np.full((22, W, 3), 24, 'u1')); text(foot, 32, c=(205, 205, 205))
    im = np.vstack(parts); q = 93
    while True:
        cv2.imwrite(str(path), im[..., ::-1], [1, q])
        if path.stat().st_size < 1_000_000 or q < 70: break
        q -= 3
    print(path, im.shape, path.stat().st_size, 'quality', q)


def dbl(a): return np.ascontiguousarray(a).repeat(2, 0).repeat(2, 1)


def owner():
    n = 196; three = lambda a, b, m: [dbl(a), dbl(b), mark(dbl(b), m, 2)]; names = ('Before finishing', 'Your picture', 'The same, marked')
    one = three(lin('beetle', 620, 5350, n, 330, 3.), g('beetle', 620, 5350, n, 330), [('ring', 81, 172, 42, 150)])
    two = three(lin('beetle', 5660, 5705, n, 170, 3.), g('beetle', 5660, 5705, n, 170), [('ring', 68, 74, 20, 17), ('ring', 104, 94, 15, 14)])
    sheet(HERE / 'sheet-1-finished-picture.jpg', 'Fault 1: wrong pieces in the black jewel beetle', 'These were made while finishing, when loose red and tan dust was covered with skin from near by. The merged photo is fine. Shown at twice real size.', [
        ('Left edge of the wing case', 'Orange scraps sit in the dark shell and dark scraps in the brown edge. The fine hairs are gone.', one, names),
        ('Right wing case', 'The bright glint has a bite out of it. Beside it lies a loose copy of a glint that is not on the beetle.', two, names)],
        'The left pictures are lightened so that the dark parts can be compared. There is no single sharp shot for these two places.')
    rows = []; names = ('Single sharp shot', 'Merged picture', 'The same, marked')
    for t, sub, (x, y), k, m in (('Fault 2: a blue slab on dark wing', 'The single shot is dark there. The slab is blurred light from shots far out of focus.', (2628, 2984), None, ('ring', 100, 100, 26, 34)),
                                 ('Fault 2 again: an orange ball, a blue curtain', 'Only dark, clear wing in the single shot.', (1824, 3471), None, ('ring', 112, 104, 36, 32)),
                                 ('Fault 3: a blue patch has gone dark', 'A blue scale shines through the upper wing. The merged picture has a dark hole there with a few blue crumbs.', (2843, 3018), None, ('ring', 95, 98, 35, 42))):
        rows.append((t, sub, three(shot('dragonfly', x, y, n, n, .5, k), lin('dragonfly', x, y, n, n, .5), [m]), names))
    sheet(HERE / 'sheet-2-merged-dragonfly.jpg', 'Two faults of the merge: the dragonfly', 'The program makes these when it joins the shots, beside very bright places. Shown at twice real size.', rows,
          'All pictures in a row have the same brightness. The right one is a copy with a ring.')


def rows():
    B = 100
    def save(name, cells, titles, z=2, q=88):
        cv2.imwrite(str(HERE / name), mat.row(cells, titles, z)[..., ::-1], [1, q]); print(name, (HERE / name).stat().st_size)
    n = 150
    for name, s, x, y, st in (('h1-1-red.jpg', 'beetle', 3603, 3811, 1.7), ('h5-1-ball.jpg', 'dragonfly', 1824, 3471, .5), ('h5-2-hollow.jpg', 'dragonfly', 2843, 3018, .5), ('h5-4-fog.jpg', 'beetle', 3546, 3873, 2.6), ('h2-2-violet.jpg', 'scarab', 5007, 5785, 1.5), ('h4-2-stripes.jpg', 'dragonfly', 1650, 3896, 1.4)):
        m = 100 if s != 'beetle' or name[:4] == 'h5-4' else 75
        if name[:4] == 'h5-4': m = 130
        c = [shot(s, x, y, 2 * m, 2 * m, st), lin(s, x, y, 2 * m, 2 * m, st), g(s, x, y, 2 * m, 2 * m) if s in mat.FINAL else seen(s, x, y, 2 * m, 2 * m)]
        save(name, c, ['sharp shot', 'merge, same display', 'as chosen' if s in mat.FINAL else 'as developed'])
    for name, s, x, y, st, w, h in (('h1-2-scraps.jpg', 'beetle', 620, 5340, 3., 160, 240), ('h1-2-bite.jpg', 'beetle', 5650, 5705, 3., 120, 90), ('h2-1-torn.jpg', 'second', 2030, 5950, 3., 160, 240), ('h5-3-fringe.jpg', 'second', 2145, 6420, 3., 100, 100), ('h2-3-hair.jpg', 'scarab', 3694, 6550, 3., 160, 160),
                                    ('h2-4-lobe.jpg', 'beetle', 4507, 2066, 3., 200, 200), ('h2-5-half.jpg', 'beetle', 2334, 1630, 3., 160, 120), ('h3-1-net.jpg', 'scarab', 3738, 3135, 0., 90, 90)):
        save(name, [lin(s, x, y, w, h, st), g(s, x, y, w, h)], ['merge', 'as chosen'], 4 if w == 90 else 2, 90)


mat.guard(2.4)
{'owner': owner, 'rows': rows}[sys.argv[1]]()
