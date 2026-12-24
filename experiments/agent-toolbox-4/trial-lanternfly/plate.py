# plate.py: a labelled plate of the lanternfly. The plate is DATA (labels, details, notes), then one loop that sets it.
# A place is x, y in the upright master, so every label stays on its part if the figure moves or is scaled.
import numpy as np, cv2, tifffile
from PIL import Image, ImageDraw, ImageFont
cv2.setNumThreads(4)
CW, CH = 3200, 3660                       # the sheet
FIG = dict(scale=.300, turn=13, left=640, top=440)      # the figure: master to sheet
INK, DIM, LINE = (226, 220, 206), (150, 146, 138), (176, 170, 156)
F = 'C:/Windows/Fonts/'
def font(n, s): return ImageFont.truetype(F + n, s)
ROM, ITA = 'constan.ttf', 'constani.ttf'

labels = [  # words, a second line, the place on the animal, height of the label on the sheet
    ('Head', 'seen from above', (2090, 1180), 470),
    ('Base of the antenna', 'orange, under the eye', (1880, 1722), 770),
    ('Shield (pronotum)', 'with white flocks, see note 1', (2060, 1800), 920),
    ('Fore leg', '', (900, 1720), 620),
    ('Middle of the thorax', '(mesonotum)', (2130, 2230), 1070),
    ('Middle leg', '', (700, 3600), 1290),
    ('Front wing', 'leathery part, grey', (1420, 3830), 1450),
    ('Black spot', '', (1380, 4830), 1640),
    ('Foot, with its claws', '', (560, 5420), 1860),
    ('Hind foot', '', (640, 6060), 2070),
    ('Net of pale veins', 'over black membrane', (1560, 7300), 2330),
]
details = [  # letter, words, centre on the master, width on the master, picture, x, y, size on the sheet
    ('a', 'The right eye: its facets, and white flocks', (2580, 1290), 720, 'v2', 2620, 440, 500),
    ('b', 'Where a black spot ends in the red field', (4070, 3560), 620, 'v2', 2620, 1030, 500),
    ('c', 'Where the leathery part turns into the net', (5080, 5760), 780, 'v2', 2620, 1620, 500),
    ('d', 'The wing\u2019s rim: a fringe of short bristles', (5650, 7780), 560, 'v2', 2620, 2210, 500),
    ('e', 'A toothed scale, not the animal\u2019s own.\nShown as captured; covered in the figure', (3578, 7388), 330, 'plain-owner-key', 1330, 2820, 400),
]
M0 = np.load('src/up.npy', mmap_mode='r'); H, W = M0.shape[:2]
R = cv2.getRotationMatrix2D((W / 2, H / 2), -FIG['turn'], 1)
sub = np.load('src/sub.npy'); q = np.argwhere(sub[::4, ::4] > 0)[:, ::-1] * 4.
p = q @ R[:, :2].T + R[:, 2]; lo, hi = p.min(0), p.max(0)
A = R.copy() * FIG['scale']; A[:, 2] += np.array([FIG['left'], FIG['top']]) - lo * FIG['scale']
def on(pt): return A[:, :2] @ np.array(pt, float) + A[:, 2]
def lin(a): return np.where(a <= .04045, a / 12.92, ((a + .055) / 1.055) ** 2.4).astype('f4')
def cod(a): a = np.clip(a, 0, 1); return np.where(a <= .0031308, 12.92 * a, 1.055 * np.maximum(a, 1e-9) ** (1 / 2.4) - .055)
PIC = {}
def pic(n):
    if n not in PIC: PIC.clear(); PIC[n] = lin(np.rot90(tifffile.imread(f'out/{n}.tiff')).astype('f4') / 65535)
    return PIC[n]
sheet = np.zeros((CH, CW, 3), 'f4')
b = cv2.GaussianBlur(pic('v2'), (0, 0), .42 / FIG['scale']); f = cv2.warpAffine(b, A, (CW, CH), flags=cv2.INTER_LINEAR); del b
f = np.clip(f + .45 * (f - cv2.GaussianBlur(f, (0, 0), .8)), 0, 1); sheet = cod(f)
boxes = []
for L, words, c, w, n, x, y, s in details:                     # each detail is turned like the figure
    z = s / w; D = R.copy() * z; m = R[:, :2] @ np.array(c, float) + R[:, 2]; D[:, 2] += s / 2 - m * z
    src = pic(n); r = int(w)                                 # cut first, so that a blur stays small
    x0, y0 = max(c[0] - r, 0), max(c[1] - r, 0); cut = np.ascontiguousarray(src[y0:c[1] + r, x0:c[0] + r])
    if z < 1: cut = cv2.GaussianBlur(cut, (0, 0), .42 / z)
    D[:, 2] += D[:, :2] @ np.array([x0, y0], float)
    sheet[y:y + s, x:x + s] = cod(cv2.warpAffine(cut, D, (s, s), flags=cv2.INTER_CUBIC))
    boxes.append((L, words, on(c), w * FIG['scale'], x, y, s, z / FIG['scale']))
im = (sheet * 255 + .5).astype('uint8').copy()
def line(a, b, col=LINE, t=1):
    k = 16; cv2.line(im, tuple(int(round(v * k)) for v in a), tuple(int(round(v * k)) for v in b), col, t, cv2.LINE_AA, 4)
def ring(c, r=5): cv2.circle(im, (int(c[0] * 16), int(c[1] * 16)), r * 16, INK, 1, cv2.LINE_AA, 4)
def box(x, y, w, h, col=LINE): [line(*s, col) for s in (((x, y), (x + w, y)), ((x + w, y), (x + w, y + h)), ((x + w, y + h), (x, y + h)), ((x, y + h), (x, y)))]
LX, RX = 90, 520                                           # labels stand on one left edge, leaders start on one line
for words, more, pt, y in labels:
    e = on(pt); line((RX, y), (RX + 50, y)); d = e - np.array([RX + 50, y]); d = d * (1 - 5 / np.linalg.norm(d)); line((RX + 50, y), (RX + 50 + d[0], y + d[1])); ring(e)
for L, words, c, w, x, y, s, z in boxes:
    box(c[0] - w / 2, c[1] - w / 2, w, w, INK); box(x, y, s, s)
    if L == 'e': line((c[0], c[1] + w / 2), (x + s / 2, y))
    else: line((c[0] + w / 2, c[1]), (x - 60, y + s / 2)); line((x - 60, y + s / 2), (x, y + s / 2))
len_px = hi[1] - lo[1]
bx, by = 90, 3385; bw = 1000 * FIG['scale']; line((bx, by), (bx + bw, by), INK, 2); line((bx, by - 9), (bx, by + 9), INK, 2); line((bx + bw, by - 9), (bx + bw, by + 9), INK, 2)
line((90, 330), (CW - 80, 330)); line((90, 3310), (CW - 80, 3310))
I = Image.fromarray(im); d = ImageDraw.Draw(I)
def text(x, y, s, n=ROM, z=30, col=INK, **k): d.multiline_text((x, y), s, font=font(n, z), fill=col, spacing=11, **k)
text(90, 120, 'Lycorma delicatula', ITA, 118); text(CW - 80, 176, 'The lanternfly, from above', ROM, 46, INK, anchor='ra')
text(CW - 80, 246, 'wings closed, head up', ITA, 34, DIM, anchor='ra')
for words, more, pt, y in labels:
    text(LX, y - 21, words, ROM, 34)
    if more: text(LX, y + 21, more, ITA, 27, DIM)
for L, words, c, w, x, y, s, z in boxes:
    text(x + 12, y + 6, L, ITA, 40)
    text(c[0] - w / 2 - 8, c[1] - w / 2 - 6, L, ITA, 32, INK, anchor='ra')
    if L == 'e': text(x + s + 24, y + 20, words + f'\n{z:.1f} times the figure', ITA, 27, DIM)
    else: text(x, y + s + 10, words + f'\n{z:.1f} times the figure', ITA, 24, DIM)
text(90, 3405, '1,000 pixels of the master', ROM, 28)
text(90, 3450, 'In millimetres: not measured.\nThe owner\u2019s to give. No record\nread here holds a scale.', ITA, 27, DIM)
def col(x, head, body): text(x, 3350, head, ROM, 30); text(x, 3397, body, ROM, 25, DIM)
BW = (hi[0] - lo[0])
col(700, 'Notes', '1. White flocks on the head, the eyes and the shield:\n    the animal\u2019s wax, or dirt. Not settled, so left.\n'
    '2. Names of parts are the agent\u2019s reading of the picture,\n    for the owner to confirm. The red may belong to the\n    front wing or shine through it. Not settled.')
col(1500, 'The photograph', '136 focus planes, four shots a plane, one merge by Strehl.\nSource: the render\u2019s log.\n'
    'Toned; legs lifted 1.6 stops, head 0.8; the light evened\nfrom side to side; the yellow of the wing made quieter;\nall outside the animal cut to black; DRAWN % drawn.'.replace('DRAWN', '%.2f' % (100 * np.load('src/drawn.npy').sum() / sub.sum())))
col(2330, 'The owner\u2019s to give', 'Name: from the owner\u2019s library list. Its author and year.\nPlace, date, collector, sex: no record seen.\nSize: see the bar. In the picture the animal is\n'
    f'{len_px / 1000:.1f} thousand pixels long, legs included,\nand {BW / 1000:.1f} thousand wide.')
I.save('out/lanternfly-plate.png'); I.save('out/lanternfly-plate.jpg', quality=95)
I.resize((1600, 1830), Image.LANCZOS).save('out/plate-half.png'); print('length', len_px, 'width', BW)
