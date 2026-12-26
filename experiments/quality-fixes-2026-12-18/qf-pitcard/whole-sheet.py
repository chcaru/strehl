"""One sheet a subject for a telephone, 1,216 px wide: the pair at native px, each px shown 2 x 2, then the whole picture reduced.
    python -B whole-sheet.py <subject>        reads sheets/<subject>-unset.tiff and -cure.tiff (strehl develop), writes sheets/<subject>.jpg"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib
import numpy as np, tifffile
from PIL import Image, ImageDraw, ImageFont
S = pathlib.Path(os.environ['PITCARD']) / 'sheets'
F = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/' + ('segoeuib.ttf' if b else 'segoeui.ttf'), n)
W, CW, CH, GAP = 1216, 302, 210, 8
PLAIN = 'Both sides are one Develop recipe on two merges, without the hand work of the finished picture. Crops are 302 x 210 px of the photograph, each px shown 2 x 2; x, y is the middle of the crop, its first px in brackets.'
T = {
 'dragonfly': dict(title='Dragonfly wing', left="today's default", right='the cure',
  head=['Left: today\'s default. Right: the cure, that is the haze rule and the second read together. This pair is the whole step from today.', 'Developed at your saved settings. ' + PLAIN],
  gains=[(969, 1649, 'The skin of the wing comes back from under a flat grey film, and its edge vein with it.'), (1489, 3209, 'The same further down: surface, colours and veins.'),
         (1049, 1329, 'A whole edge vein that is not there today.'), (2960, 3570, 'Veins and fine grain. Detail held, against the sharpest shot: 22 % today, 107 % with the cure.'),
         (1613, 4091, 'A ball of blurred light is gone.'), (1824, 3471, 'The orange ball is nearly gone. Place too bright: 95 % today, 14 % with the cure.'),
         (2628, 2984, 'A false blue lobe beside the bright field is nearly gone. Too bright: 38 % to 11 %.')],
  prices=[(2797, 3015, 'PRICE. New false light, blue and red, round the dark cross. Too bright: 4 % today, 20 % with the cure; too dark 59 % to 24 %.'),
          (2212, 4552, 'NOT CURED. The pink cloud under the bright grains stays: too bright 16 % to 11 %.'), (2329, 5289, 'NOT CURED. The dark hole is only half filled: too dark 92 % to 50 %. The faint disc is new.')],
  count=['Counted between this pair, on the kept part of the wing where every shot can be asked (3,075 squares of 40 px with drawing):', 'Lost drawing back: 139 of 177 squares. Too bright: 40 squares gone, 34 new. Too dark: 152 gone, none new.',
         'Counted on the whole picture, without the shots: drawing comes back in 1,094 squares and goes in 10. Of 2,453 glints 72 more than double their light and 2 lose over half; torn px in glints: 2,205 mended, 551 new.']),
 'beetle': dict(title='Black jewel beetle', left='chosen recipe, haze rule on', right='the cure',
  head=['Left: chosen recipe, haze rule on. Right: the same with the second read, and the haze rule from the next finer size on.', 'So this pair shows only the last step. What the haze rule brought or cost is on both sides. ' + PLAIN],
  gains=[(4953, 3593, 'The orange tuft is whole again. Place too dark: 33 % before, 1 % with the cure.'), (2665, 3993, 'The grain beside the bright rim comes back from under a flat patch.'), (2865, 3833, 'Hairs that were a grey smear.'),
         (2305, 2393, 'The inside of a pit: red blots gone, scales back.'), (4193, 3913, 'Grain under a green film.'), (4208, 3504, 'The green veils over the skin are gone. Too bright: 22 % before, 0 % with the cure.'), (1700, 7405, 'A torn glint (middle) is whole again.')],
  prices=[(3759, 3168, 'NOT CURED. The green fog stays. Too bright: 59 % before, 52 % with the cure.'), (4025, 3593, 'NOT CURED. The green shade beside the glint stays, and the skin under the glint counts as a little darker: the one new dark square.'),
          (5198, 3032, 'NO CHANGE between these two. Dark skin that the haze rule had already made a little lighter.')],
  count=['Counted between this pair, on the kept part of the shield where every shot can be asked (1,578 squares of 40 px with drawing):', 'Lost drawing back: 15 of 19 squares. Too bright: 16 squares gone, none new. Too dark: 24 gone, 1 new.',
         'Counted on the whole picture, without the shots: drawing comes back in 155 squares and goes in none. Of 4,091 glints 2 more than double their light and none loses half; torn px in glints: 286 mended, 354 new.']),
 'scarab': dict(title='Green scarab', left='chosen recipe, haze rule on', right='the cure',
  head=['Left: chosen recipe, haze rule on. Right: the same with the second read.', 'So this pair shows only the last step. What the haze rule brought or cost is on both sides. ' + PLAIN],
  gains=[(4777, 6509, 'A fine line along the rim of the shell that was a flat band.'), (4371, 4937, 'A pit gets its floor back (middle left). Detail held, against the sharpest shot: 71 % before, 95 % with the cure.'), (4989, 5615, 'The violet skin gets its grain and its blue back.'),
         (2849, 5785, 'A torn glint is whole again.'), (3057, 4269, 'Flat patches between the ridges get their drawing back.')],
  prices=[(3177, 1989, 'PRICE. A clean glint (middle) breaks up and has a third of its light left. Eight glints of 7,279 in the picture lose over half.'), (3737, 2189, 'PRICE. The same at another glint.'),
          (4500, 4720, 'PRICE. Beside this glint the fine detail falls from 43 % to 24 % of the sharpest shot.'), (4320, 4863, 'NO PRICE after all: the bright rim of this glint, seen in the bare merge, is not in the finished light of either side (0.1 % and 0.3 %).')],
  count=['Counted between this pair, on the kept part of the shell where every shot can be asked (447 squares of 40 px with drawing):', 'Lost drawing back: 4 of 8 squares, but 2 newly lost by number. Too bright: none on either side. Too dark: 7 gone, none new.',
         'Counted on the whole picture, without the shots: drawing comes back in 222 squares and goes in 14. Of 7,279 glints 2 more than double their light and 8 lose over half; torn px in glints: 551 mended, 393 new.'])}


def lines(text, font, width):
    out, now = [], ''
    for word in text.split():
        if font.getlength(now + ' ' + word) > width:
            out.append(now); now = word
        else:
            now = (now + ' ' + word).strip()
    return out + [now]


def main(name):
    t = T[name]
    A = [np.rot90(tifffile.memmap(S / f'{name}-{a}.tiff', mode='r')) for a in ('unset', 'cure')]
    H, wide = A[0].shape[:2]
    parts = []

    def words(text, size=26, bold=False, fill=(225, 225, 225), pad=6):
        f = F(size, bold); ls = lines(text, f, W - 20); h = int(size * 1.32)
        im = Image.new('RGB', (W, h * len(ls) + 2 * pad), (18, 18, 18)); d = ImageDraw.Draw(im)
        for i, l in enumerate(ls):
            d.text((10, pad + i * h), l, font=f, fill=fill)
        parts.append(im)

    def sides():
        im = Image.new('RGB', (W, 38), (50, 50, 50)); d = ImageDraw.Draw(im)
        d.text((10, 3), t['left'], font=F(25, True), fill=(255, 220, 140)); d.text((W // 2 + 10, 3), t['right'], font=F(25, True), fill=(160, 235, 170)); parts.append(im)

    def pair(x, y, text):
        x0, y0 = min(max(x - CW // 2, 0), wide - CW), min(max(y - CH // 2, 0), H - CH)
        words(f'{x}, {y} [{x0}, {y0}]   {text}', 25, fill=(255, 175, 150) if text.startswith('PRICE') else (225, 225, 225))
        im = Image.new('RGB', (W, 2 * CH + 6), (120, 120, 120))
        for i, a in enumerate(A):
            c = (np.asarray(a[y0:y0 + CH, x0:x0 + CW]) / 257 + .5).astype('u1').repeat(2, 0).repeat(2, 1)
            im.paste(Image.fromarray(c), (i * (2 * CW + GAP), 0))
        parts.append(im)

    words(t['title'] + ': the second read', 40, True, (255, 255, 255))
    words('Author-checked, in review', 30, True, (255, 150, 120))
    for h in t['head']:
        words(h)
    words('What is better', 32, True, (160, 235, 170)); sides()
    for p in t['gains']:
        pair(*p)
    words('What it costs, and what stays', 32, True, (255, 175, 150)); sides()
    for p in t['prices']:
        pair(*p)
    words('In numbers', 32, True, (255, 255, 255))
    for c in t['count']:
        words(c)
    words('The whole picture, reduced: for orientation only', 28, True, (255, 255, 255)); sides()
    im = Image.new('RGB', (W, round(604 * H / wide)), (120, 120, 120))
    for i, a in enumerate(A):
        k = 5
        s = np.zeros((H // k, wide // k, 3), 'f4')
        for r in range(0, H // k, 64):
            b = np.asarray(a[r * k:min(r + 64, H // k) * k, :wide // k * k], 'f4')
            s[r:r + 64] = b.reshape(-1, k, wide // k, k, 3).mean((1, 3))
        im.paste(Image.fromarray((s / 257 + .5).astype('u1')).resize((604, im.height), Image.LANCZOS), (i * 612, 0))
    parts.append(im)
    out = Image.new('RGB', (W, sum(p.height for p in parts)))
    y = 0
    for p in parts:
        out.paste(p, (0, y)); y += p.height
    out.save(S / f'{name}.jpg', quality=90, subsampling=0)
    print(name, out.size, (S / f'{name}.jpg').stat().st_size)


for n in sys.argv[1:]:
    main(n)
