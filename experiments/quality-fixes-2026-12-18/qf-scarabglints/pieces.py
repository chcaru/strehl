"""Every piece of the mask over the whole animal, to be looked at one by one: python -B pieces.py <folder of the mixed master> [folder for the sheets]
Largest first, at native size (one px of the picture is one px of the sheet), 3 columns a piece: the cure, the mix, the mix with the mask's edge. A piece larger
than 400 px is cut into parts. Under each: its number, x,y of its middle in the upright master, its px, and words where they hold:
OUTLINE  it touches the ground or the chosen outline   PALE  its light in the mix has little colour (least of the three over most, middle, over .35): scale, skin, hair?
WINDOW   it lies in one of the three kept windows, where it was looked at before
One brightness a piece: white is the brightest 1.5 % of the cure there. Said first: how much of the frame and of the animal the mask takes, and its largest pieces."""
from base import *
import csv

folder = pathlib.Path(sys.argv[1]); out = pathlib.Path(sys.argv[2]) if len(sys.argv) > 2 else folder / 'pieces'; out.mkdir(parents=True, exist_ok=True)
TILE, PAD, WIDE, HIGH, BIG = 400, 14, 1640, 1500, 2000
m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); on = np.ascontiguousarray(m >= 128).astype(np.uint8); LINE = cv2.imread(str(HERE.parents[2] / 'finishes/green-scarab-a2/chosen/outline.png'), 0)
n, lab, st, mid = cv2.connectedComponentsWithStats(on, None, None, None, 8, cv2.CV_32S); order = np.argsort(-st[1:, 4], kind='stable') + 1; px = st[order, 4]
seen = [(*w.where(0, 0), w.shape) for w in (arms.place(k, 256) for k in ('scarab-1', 'scarab-2', 'scarab-3'))]; animal = LINE > 127
print(f'the mask: {int(on.sum())} px, {on.mean():.2%} of the frame, {on[animal].mean():.2%} of the animal, {int(on[~animal].sum())} px outside its outline; {n - 1} pieces, the largest {int(px[0])} px; {int((px > BIG).sum())} over {BIG} px hold {px[px > BIG].sum() / px.sum():.0%} of it')
for x, y, (h, wd) in seen:
    print(f'  in the window at {x},{y}: {on[y:y + h, x:x + wd].mean():.2%}')
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055); show = lambda v, white: (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
page = np.zeros((HIGH, WIDE, 3), np.uint8); X = Y = tall = 0; k = 0; rows = []; H, W = on.shape


def put(im):
    """The next free place on the sheets, row by row."""
    global page, X, Y, tall, k
    h, w = im.shape[:2]
    if X + w > WIDE: X, Y, tall = 0, Y + tall + 4, 0
    if Y + h > HIGH: cv2.imwrite(str(out / f'sheet-{k:02}.png'), page); page[:] = 0; k += 1; X = Y = tall = 0
    page[Y:Y + h, X:X + w] = im; X += w + 8; tall = max(tall, h); return k


for i, c in enumerate(order, 1):
    x, y, w, h, area = (int(v) for v in st[c]); r = np.s_[y:y + h, x:x + w]; mine = lab[r] == c; cx, cy = (int(v) for v in mid[c]); part = strip(folder / 'master.tiff', y, x, h, w)[mine]
    pale = float(np.median(np.maximum(part.min(1), 0) / np.maximum(part.max(1), 1e-6))); near = LINE[max(0, y - 3):y + h + 3, max(0, x - 3):x + w + 3]
    words = [s for s, z in (('OUTLINE', bool((near < 250).any() and (cv2.dilate(np.pad(mine, 3).astype(np.uint8), np.ones((7, 7), np.uint8))[:near.shape[0], :near.shape[1]] * (near < 250)).any())), (f'PALE {pale:.2f}', pale > .35),
                             ('WINDOW', any(a <= cx < a + wd and b <= cy < b + h_ for a, b, (h_, wd) in seen))) if z]
    x0, y0, x1, y1 = max(0, x - PAD), max(0, y - PAD), min(W, x + w + PAD), min(H, y + h + PAD); at = None
    for b in range(y0, y1, TILE):
        for a in range(x0, x1, TILE):
            hh, ww = min(TILE, y1 - b), min(TILE, x1 - a); s = np.s_[b:b + hh, a:a + ww]
            if not (lab[s] == c).any(): continue
            old, new = strip(MASTER['cure'], b, a, hh, ww), strip(folder / 'master.tiff', b, a, hh, ww); white = min(max(float(np.quantile(old.max(2), .985)), .01), 1.5); t = [show(v, white) for v in (old, new, new)]
            e = t[2].copy(); cv2.drawContours(e, cv2.findContours(on[s].copy(), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t[2] = e
            im = np.hstack([np.pad(v, ((0, 0), (0, 2), (0, 0))) for v in t]); line = f'{i}: {cx},{cy} {area}px ' + ' '.join(words); wide = max(im.shape[1], 7 * len(line)); im = np.pad(im, ((0, 15), (0, wide - im.shape[1]), (0, 0)))
            cv2.putText(im, line, (1, im.shape[0] - 4), 0, .36, (255, 255, 255), 1, cv2.LINE_AA); at = put(im) if at is None else (put(im), at)[1]
    rows.append((i, cx, cy, area, w, h, f'{pale:.2f}', ' '.join(q.split()[0] for q in words), at))
cv2.imwrite(str(out / f'sheet-{k:02}.png'), page)
with open(out / 'pieces.csv', 'w', newline='', encoding='utf-8') as f:
    csv.writer(f).writerows([('number', 'x', 'y', 'px', 'wide', 'high', 'pale', 'words', 'sheet'), *rows])
print(f'{len(rows)} pieces on {k + 1} sheets in {out}; OUTLINE {sum("OUTLINE" in r[7] for r in rows)}, PALE {sum("PALE" in r[7] for r in rows)}, outside the windows {sum("WINDOW" not in r[7] for r in rows)}')
if len(rows) != n - 1 or sum(r[3] for r in rows) != int(on.sum()):
    raise SystemExit('WRONG: a piece is missing from the sheets')
