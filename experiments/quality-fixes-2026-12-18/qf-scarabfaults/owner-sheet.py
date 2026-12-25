"""owner-sheet.py OUT 'sum line': the eight worst real faults of A2, each at native pixels and doubled, with one line."""
import os, sys, numpy as np, cv2
from PIL import Image, ImageDraw, ImageFont
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import crop
EIGHT = [(4040, 1845, 'Yellow streak on the black. Blurred light, left when the shots were joined. A hand mask ends it.'),
         (3962, 1878, 'Violet and tan patches. The shots show plain skin. Made in the joining; lay the sharp shot over it.'),
         (1854, 3148, 'Grey lump with a square corner. Smooth in the shots. Made in the joining; lay the sharp shot over it.'),
         (2117, 8378, 'Blue blob. The sharp shot shows only red leg. Made in the joining; lay the sharp shot over it.'),
         (3960, 4561, 'Square blue glint with rings. Small and round in the shots. Made in the joining; lay the sharp shot over it.'),
         (3702, 2045, 'Box and comb round a gold bead. Round in the shots. Made in the joining; lay the sharp shot over it.'),
         (3728, 3685, 'Smooth lilac fill. The shots show a rough scale. Made in the joining; lay the sharp shot over it.'),
         (4720, 4885, 'Black bite beside the gold rim. Not in the shots: the cut outline of this picture. Redraw it there.')]
S, G = 254, 10; W = 2 * (3 * S + 2 * G) + 3 * G
f, big = (ImageFont.truetype('segoeui.ttf', n) for n in (23, 27))
cell = 2 * S + 96; im = Image.new('RGB', (W, 70 + 4 * cell + 60), (24, 24, 24)); d = ImageDraw.Draw(im)
d.text((G, 16), 'Green scarab, picture A2: the eight worst real faults. Left at true size, right doubled.', font=big, fill=(255, 255, 255))


def wrap(t, w):
    out, line = [], ''
    for q in t.split():
        if d.textlength(line + ' ' + q, font=f) > w: out.append(line); line = q
        else: line = (line + ' ' + q).strip()
    return out + [line]


for n, (x, y, t) in enumerate(EIGHT):
    a = (crop.side('a', x, y, S, 1) * 255 + .5).astype(np.uint8); X, Y = G + (n % 2) * (3 * S + 3 * G), 70 + (n // 2) * cell
    im.paste(Image.fromarray(a), (X, Y)); im.paste(Image.fromarray(crop.grow(a, 2)), (X + S + G, Y))
    for bx, by, s in ((X, Y, S), (X + S + G, Y, 2 * S)):                       # ticks at the edges point to the place
        for p in ((bx + s // 2, by, bx + s // 2, by + 12), (bx + s // 2, by + s - 12, bx + s // 2, by + s), (bx, by + s // 2, bx + 12, by + s // 2), (bx + s - 12, by + s // 2, bx + s, by + s // 2)): d.line(p, fill=(255, 255, 255), width=2)
    d.text((X, Y + S + 10), '%d' % (n + 1), font=ImageFont.truetype('segoeui.ttf', 60), fill=(255, 255, 255)); d.text((X, Y + S + 90), 'x %d\ny %d' % (x, y), font=big, fill=(200, 200, 200))
    for k, l in enumerate(wrap(t, 3 * S + G)): d.text((X, Y + 2 * S + 6 + 30 * k), l, font=f, fill=(255, 255, 255))
d.text((G, 70 + 4 * cell + 10), sys.argv[2], font=big, fill=(255, 255, 255))
im.save(sys.argv[1], optimize=True); print(sys.argv[1], im.size, os.path.getsize(sys.argv[1]))
