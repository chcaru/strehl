"""The sheet for the owner, by the bench's `sheet`: his chosen recipe | the new one | one sharp shot. 100 px at 4 times.   python -B owner.py"""
from lay import *; from bench import sheet
sys.modules['lay'].R_ = 72; T = ME / 'owner'; T.mkdir(exist_ok=True)
R = [('harsh', 3180, 6500, 'PICKED. Beside the seam: no flat veil, blue specks and orange strip are back'),
     ('harsh', 2620, 5660, 'PICKED. A pit: its two points and its dark hollow are back'),
     ('harsh', 2900, 7700, 'PICKED. The red band beside its light: grain in place of a flat patch'),
     ('crossed', 3300, 5180, 'PICKED, crossed light. The scar at the seam: hairs and points are back, black holes are fewer. Some stay'),
     ('crossed', 4220, 3300, 'PICKED, crossed light. Left of the glint: blue specks in place of a green patch'),
     ('crossed', 2660, 5020, 'PICKED, crossed light. The pale wedges and the grey spot by the glint are gone'),
     ('harsh', 3060, 7820, 'BY LOT, the first of ten: nearer. A flat olive patch has its grain back'), ('harsh', 3900, 3100, 'BY LOT, the second: alike'), ('harsh', 2740, 4100, 'BY LOT, the third: nearer. The veil left of the green light is gone'),
     ('crossed', 3620, 1900, 'BY LOT, crossed light, the first of ten: alike'),
     ('harsh', 3580, 3900, 'A PRICE. A false blue patch right of the hair stands in both, a little stronger in the new one'),
     ('harsh', 2740, 3700, 'A PRICE. A faint green spot below the light has moved; the sharp shot has none', '2 stops brighter')]
G = {}
for c in ('harsh', 'crossed'):
    S = sharpest(c, [r[1:3] for r in R if r[0] == c]); L = lay(c, f'owner-{c}', {(*k, v[0], v[1]) for k, v in S.items()}); G |= {(c, *k[:2]): (v, k[3]) for k, v in L.items()}
def crop(n, x, y, f):
    f = T / f'{f}.tiff'; tifffile.imwrite(f, np.ascontiguousarray(seen(n)[y - 72:y + 72, x - 72:x + 72]), photometric='rgb'); return str(f)
K = {'your chosen recipe': [], 'the new merge': [], 'one sharp shot': []}
for i, (c, x, y, *_) in enumerate(R): [K[k].append(crop(n, x, y, f'{i:02d}-{s}')) for k, n, s in zip(K, (f'{c}-unset', f'{c}-cure', G[c, x, y][0]), 'abc')]
foot = 'All three columns have the settings of the bar (exposure +3) and no hand work. The new merge is shown with the black and white numbers of the chosen one, so that only the merge differs.'
o = ME / 'body.png'; o.unlink(missing_ok=True); print(str(sheet(str(o), K, [(f'{r[3]} ({r[1]}, {r[2]})', (72, 72), *r[4:]) for r in R], size=100, foot=foot))[:300])
from PIL import Image, ImageDraw, ImageFont        # the bench's sheet has a foot and no head: the head is laid over it here
import textwrap
ft = lambda n, b='': ImageFont.truetype(f'C:/Windows/Fonts/segoeui{b}.ttf', n); im = Image.new('RGB', (1224, 1400)); d = ImageDraw.Draw(im); y = 14
for t, n, b, col in (('Second beetle: a new merge against your chosen recipe', 42, 'b', (255, 255, 255)), ('The new merge is nearer to the single shots, in both lights.', 34, 'b', (130, 255, 150)),
    ('It reads the pits and dark hollows a second time. All else is your recipe. Where today a dark place turns into a flat patch, its grain and points come back.', 28, '', (225, 225, 225)),
    ('Counted by a reviewer who did not build it, with the sides hidden. Harsh light: at the 10 places that change most it is nearer at 6, alike at 4. At 10 places by lot: nearer at 2, alike at 8. Crossed light: 8 and 2, then 1 and 9. Farther at none.', 28, '', (225, 225, 225)),
    ('The prices: two faint false patches in the harsh light, the last two rows. No new torn glint was seen, and the ground stays black at your exposure.', 28, '', (225, 225, 225)),
    ('About 1 pixel of the animal in 20 changes enough to measure, and few of them enough to see. On a whole screen you will hardly notice it. The first six rows are PICKED places, not average ones.', 28, '', (225, 225, 225))):
    line = ''
    for w in t.split() + [None]:
        if w is None or ft(n, b).getlength(f'{line} {w}') > 1196: d.text((12, y), line.strip(), col, ft(n, b)); y += int(n * 1.32); line = ''
        line += ' ' + (w or '')
    y += 12
v = np.vstack([np.asarray(im)[:y + 20], cv2.imread(str(o))[..., ::-1]]); f = ME / 'second-beetle-new-merge.png'; cv2.imwrite(str(f), v[..., ::-1]); o.unlink(); print(f, v.shape)
