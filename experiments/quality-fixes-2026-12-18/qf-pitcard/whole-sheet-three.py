"""The scarab's sheet with three columns: chosen recipe, the cure, the cure with the glint layer's limit at 3. 1,216 px wide.
    python -B whole-sheet-three.py        reads sheets/scarab-{unset,cure,cure3}.tiff (whole/develop-pair.py), writes sheets/scarab-three.jpg"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib
import numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
S = pathlib.Path(os.environ['PITCARD']) / 'sheets'
F = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), n)
W, CW, GAP = 1216, 400, 8
COL = [('chosen recipe', (255, 220, 140)), ('the cure', (160, 215, 235)), ('the cure, limit 3', (160, 235, 170))]
A = [np.rot90(tifffile.memmap(S / f'scarab-{a}.tiff', mode='r')) for a in ('unset', 'cure', 'cure3')]
H, wide = A[0].shape[:2]
parts = []


def words(text, size=26, bold=False, fill=(225, 225, 225), pad=6):
    f, ls, now = F(size, bold), [], ''
    for w in text.split():
        if f.getlength(now + ' ' + w) > W - 20:
            ls.append(now); now = w
        else:
            now = (now + ' ' + w).strip()
    ls.append(now); h = int(size * 1.32)
    im = Image.new('RGB', (W, h * len(ls) + 2 * pad), (18, 18, 18)); d = ImageDraw.Draw(im)
    for i, l in enumerate(ls):
        d.text((10, pad + i * h), l, font=f, fill=fill)
    parts.append(im)


def columns():
    im = Image.new('RGB', (W, 38), (50, 50, 50)); d = ImageDraw.Draw(im)
    for i, (t, c) in enumerate(COL):
        d.text((i * (CW + GAP) + 8, 3), t, font=F(25, True), fill=c)
    parts.append(im)


def row(x, y, text, k=2, high=280):
    w, h = CW // k, high // k
    x0, y0 = min(max(x - w // 2, 0), wide - w), min(max(y - h // 2, 0), H - h)
    words(f'{x}, {y} [{x0}, {y0}]   {text}', 25)
    im = Image.new('RGB', (W, high + 6), (120, 120, 120))
    for i, a in enumerate(A):
        im.paste(Image.fromarray((np.asarray(a[y0:y0 + h, x0:x0 + w]) / 257 + .5).astype('u1').repeat(k, 0).repeat(k, 1)), (i * (CW + GAP), 0))
    parts.append(im)


words('Green scarab: the second read, and the glint limit', 38, True, (255, 255, 255))
words('Author-checked; the cure itself is reviewed, the limit at 3 is supported by the reviewer on windows', 27, True, (255, 150, 120))
words('Left: chosen recipe, haze rule on. Middle: the same with the second read. Right: the cure with the glint layer\'s limit at 3 in place of 2.')
words('What the haze rule brought or cost is in all three. One Develop recipe on three merges, without the hand work of the finished picture. x, y is the middle of the crop, its first px in brackets.')
words('The glints: 100 x 70 px, each px shown 4 x 4', 31, True, (160, 235, 170)); columns()
for x, y, t in ((3171, 1985, 'The cure tears it; at limit 3 it is whole. Light kept: 36 % and 100 %.'), (2756, 1855, 'The same. Light kept, against the chosen recipe: 37 % in the cure.'),
                (4137, 4517, 'Torn in the chosen recipe too, and whole at limit 3. Detail held, against the sharpest shot: 38 %, 38 %, 92 %.'),
                (2154, 3779, 'A torn frame in both, a glint at limit 3.'), (2181, 3221, 'A double edge goes.'), (2991, 3499, 'Smooth again.'),
                (4275, 5312, 'Smooth again.'), (4500, 4720, 'The black specks at its left go. Detail held: 43 %, 24 %, 97 %.')):
    row(x, y, t, 4)
words('The skin: 200 x 140 px, each px shown 2 x 2', 31, True, (160, 235, 170)); columns()
for x, y, t in ((4777, 6509, 'A line along the rim that was a flat band.'), (4371, 4937, 'A pit gets its floor back. Detail held: 71 %, 95 %, 95 %.'), (4989, 5615, 'The violet skin gets its grain and its blue back.'),
                (3057, 4269, 'Flat patches between the ridges get their drawing back.')):
    row(x, y, t)
words('What stays, and what it costs', 31, True, (255, 175, 150)); columns()
row(3337, 4389, 'NOT CURED. Small glints here stay a little torn in all three.', 4)
row(1885, 7856, 'NO CHANGE from the limit on the legs: no ghost beside them.')
words('PRICE. Every shot is read twice. One run each on a busy PC, no timing: 104 s before, 138 s and 133 s with the cure.', fill=(255, 175, 150))
words('In numbers', 31, True, (255, 255, 255))
words('On the kept part of the shell where every shot can be asked: of 8 squares with lost drawing 4 come back with the cure and 6 at limit 3; newly lost 2 and none. Too dark squares gone: 7 and 9, none new. Too bright: none in any. Small counts: a direction, no share.')
words('Glints of the whole picture that lose over half their light against the chosen recipe: 23 of 7,699 with the cure (the reviewer\'s count) and 5 at limit 3. Looked at, those 5 are false edges that rightly go.')
words('On the dark ground and dark skin the limit changes no px by over 2 steps.')
words('The whole picture, reduced: for orientation only', 28, True, (255, 255, 255)); columns()
im, k = Image.new('RGB', (W, round(CW * H / wide)), (120, 120, 120)), 8
for i, a in enumerate(A):
    s = np.zeros((H // k, wide // k, 3), 'f4')
    for r in range(0, H // k, 64):
        b = np.asarray(a[r * k:min(r + 64, H // k) * k, :wide // k * k], 'f4')
        s[r:r + 64] = b.reshape(-1, k, wide // k, k, 3).mean((1, 3))
    im.paste(Image.fromarray((s / 257 + .5).astype('u1')).resize((CW, im.height), Image.LANCZOS), (i * (CW + GAP), 0))
parts.append(im)
out, y = Image.new('RGB', (W, sum(p.height for p in parts))), 0
for p in parts:
    out.paste(p, (0, y)); y += p.height
out.save(S / 'scarab-three.jpg', quality=90, subsampling=0)
print(out.size, (S / 'scarab-three.jpg').stat().st_size)
