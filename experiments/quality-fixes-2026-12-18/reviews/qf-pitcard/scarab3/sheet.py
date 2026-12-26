"""The sheet for the owner: chosen | new | one sharp shot, 66 px at 6x, his own Develop settings.   python -B sheet.py"""
from pics import *
from PIL import Image, ImageDraw, ImageFont
import textwrap
A = [(3392, 2172, 'Three small glints were torn. Two are whole now, the middle one nearly.'), (2038, 2806, 'A bright ridge was eaten into. Now it is solid.'), (3869, 5334, 'The glint had a ragged left side and stripes.'), (3572, 1984, 'A broken ring is one bright point again.'), (3787, 2436, 'Two false bars beside the glint are gone.'), (3784, 4459, 'A hollow glint is full. The flat patch at its left has its grain.')]
B = [(3216, 3228, 'The seam between the wing cases: a flat band has its blue points back.'), (3957, 4722, 'The dark green side of a pit has its drawing back.')]
D = [(2387, 4061, 'NOT CURED. A yellow stain by the glint stays.'), (2971, 3034, 'NOT CURED. This glint is torn before and after.'), (3337, 4389, 'NOT CURED. Small glints here stay a little torn. No kept shot at this place.')]
f = SEEN / 'where.json'; R = A + B + D
if not f.exists():
    p = [(x, y) for x, y, _ in R if within(x, y, HALF + PAD)]; sh = sharpest(p); f.write_text(json.dumps([[*q, w, sh[q][1]] for q, w in lay('sheetshot', sh).items()]))
wh = {(x, y): (w, s) for x, y, w, s in json.loads(f.read_text())}; print(wh)
W_ = 1216; ft = lambda n, b=False: ImageFont.truetype('C:/Windows/Fonts/%s.ttf' % ('segoeuib' if b else 'segoeui'), n); parts = []
def text(s, n=30, b=False, c=(225, 225, 225), pad=8):
    F = ft(n, b); lines, cur = [], ''
    for w in s.split():
        if F.getlength((cur + ' ' + w).strip()) > W_ - 24: lines.append(cur); cur = w
        else: cur = (cur + ' ' + w).strip()
    lines.append(cur); h = int(n * 1.32); im = Image.new('RGB', (W_, h * len(lines) + 2 * pad), (18, 18, 18)); d = ImageDraw.Draw(im); [d.text((12, pad + i * h), l, c, F) for i, l in enumerate(lines)]; parts.append(np.asarray(im))
def heads(names):
    im = Image.new('RGB', (W_, 46), (52, 52, 52)); d = ImageDraw.Draw(im); w = (W_ + 14) // len(names); [d.text((12 + i * w, 3), s, c, ft(29, True)) for i, (s, c) in enumerate(names)]; parts.append(np.asarray(im))
def row(x, y, cap):
    c = [cut('C', 'n', x, y, 33), cut('K3', 'n', x, y, 33), cut(wh[x, y][0], 'n', x, y, 33) if (x, y) in wh else np.full((66, 66, 3), 45, 'u1')]; g = np.full((396, 14, 3), 90, 'u1'); t = [v.repeat(6, 0).repeat(6, 1) for v in c]
    text(cap, 28); text('at %d, %d' % (x, y) + (', shot %d of 182' % (wh[x, y][1] + 1) if (x, y) in wh else ''), 20, c=(150, 150, 150), pad=2); parts.append(np.hstack([t[0], g, t[1], g, t[2]])[:, :W_])
H3 = [('YOUR CHOSEN ONE', (255, 205, 110)), ('NEW', (130, 255, 150)), ('ONE SHARP SHOT', (190, 190, 190))]
text('Green scarab: the new merge against the one you chose', 42, True, (255, 255, 255)); text('The new one is nearer to the shots. No false light was found that it adds.', 34, True, (130, 255, 150))
text('It reads every shot a second time and lets more of a glint through before it calls the glint false. Both have your Develop settings, without later hand work, shown here without HDR. The sharp shot is the judge.', 28)
text('Every tile is 66 pixels wide, shown 6 times larger. The first eight rows are places with a clear gain, not average ones. At full size look for whole glints and for grain in the dark places. At your Web size the gain is slight.', 28)
text('Who counted what', 36, True, (255, 255, 255))
text('All of it by a reviewer that did not build the new merge. The builder found the same 5 of 7,699.', 28)
for s in ('Blind, 28 places, sides mixed: the new one is nearer to the sharp shot at 24, alike at 4, farther at none.', 'Torn glints in the whole picture: 85 before, 42 now.', 'Small squares that had lost their drawing, where the shots could be asked: 29 of 73 have it back, none is newly lost.', 'Of 7,699 glints, 5 lose over half their light. Three could be asked of the shots: they are false bars that go. The other two look the same, but no shot was kept there.', 'Black ground: no change at your exposure.'): text('•  ' + s, 28)
text('Glints', 36, True, (255, 255, 255)); heads(H3); [row(*r) for r in A]
text('Dark places', 36, True, (255, 255, 255)); heads(H3); [row(*r) for r in B]
text('What stays', 36, True, (255, 150, 120)); heads(H3); [row(*r) for r in D]
text('The whole picture, made small', 36, True, (255, 255, 255)); heads(H3[:2]); s = [cv2.resize(np.round(np.asarray(seen(a, 'web')) / 257).astype('u1'), (601, round(601 * 2546 / 1697)), interpolation=cv2.INTER_AREA) for a in ('C', 'K3')]; parts.append(np.hstack([s[0], np.full((len(s[0]), 14, 3), 90, 'u1'), s[1]]))
im = np.vstack(parts); print(im.shape, [p.shape for p in parts if p.shape[1] != W_]); Image.fromarray(im).save(Q / 'scarab-new-against-chosen.jpg', quality=93, subsampling=0)
