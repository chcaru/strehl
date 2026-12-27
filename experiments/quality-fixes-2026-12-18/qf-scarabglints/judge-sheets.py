"""The pieces of a trial mix outside the windows, twice as large, to be judged: python -B judge-sheets.py <folder of the mix> <folder for the sheets> <big|small|numbers...> [times]
The cure, the mix, the mix with the mask's edge; one brightness a piece. big: over 300 px, the largest first. small: 40 by lot (seed 20261228) of those of 300 px or less that hold a
core. Under each: number, x,y, px, and two aids that decide nothing: `odd`, px that are red, violet or blue in the mix and have no such px of the cure within 3 px;
`dim`, the drawing of 1 to 2 px of the mix over the cure's, where the piece is dim (under .25), 1.0 = the same. It writes core.csv: which small pieces hold a core."""
from base import *
import csv
import mask as M

folder, out, what = pathlib.Path(sys.argv[1]), pathlib.Path(sys.argv[2]), sys.argv[3:]; out.mkdir(parents=True, exist_ok=True); S = int(what.pop()) if len(what) > 1 and what[-1] in ('1', '2', '3', '4') else 2
ON = next(G.glob('whole/green-scarab/*/master.tiff')); m = np.rot90(np.load(folder / 'mask.npy', mmap_mode='r'), 1); H, W = m.shape
rows = [r for r in csv.DictReader(open(folder / 'pieces/pieces.csv', encoding='utf-8')) if 'WINDOW' not in r['words']]
n, lab, st, mid = cv2.connectedComponentsWithStats(np.ascontiguousarray(m >= 128).astype(np.uint8), None, None, None, 8, cv2.CV_32S); order = np.argsort(-st[1:, 4], kind='stable') + 1
curve = lambda v: np.where(v <= .0031308, v * 12.92, 1.055 * np.maximum(v, 1e-9) ** (1 / 2.4) - .055); show = lambda v, white: (np.clip(curve(np.clip(v / white, 0, 1)), 0, 1) * 255).round().astype(np.uint8)[..., ::-1]
box = lambda i: tuple(int(v) for v in st[order[i - 1]][:4])


def core(i):
    x, y, w, h = box(i); return float((strip(ON, y, x, h, w) @ M.CAMERA).max(2)[lab[y:y + h, x:x + w] == order[i - 1]].max())


if what == ['small']:
    small = [int(r['number']) for r in rows if int(r['px']) <= 300]; has = {i: core(i) for i in small}; yes = [i for i in small if has[i] >= 1]
    csv.writer(open(folder / 'core.csv', 'w', newline='')).writerows([('number', 'core'), *has.items()]); print(f'{len(small)} pieces of 300 px or less, {len(yes)} hold a core; {len(small) - len(yes)} go back unseen')
    todo = sorted(int(i) for i in np.random.default_rng(20261228).permutation(yes)[:40])
else:
    todo = [int(r['number']) for r in rows if int(r['px']) > 300] if what == ['big'] else [int(v) for v in what]
page, X, Y, tall, k, first = np.zeros((1500, 1500, 3), np.uint8), 0, 0, 0, 0, None


def flush(last):
    global page, k, first, X, Y, tall
    cv2.imwrite(str(out / f'judge-{k:02}.png'), page); print(f'judge-{k:02}: {first} to {last}'); page = np.zeros_like(page); k += 1; first = None; X = Y = tall = 0


def odd(v):
    r, g, b = np.moveaxis(v, -1, 0); return (v.max(2) > .03) & ((r > 2.2 * np.maximum(g, .004)) | (b > 1.8 * np.maximum(g, .004)))


prev = None
for i in todo:
    x, y, w, h = box(i); s = S
    while 3 * (w + 28) * s > 1500 or (h + 28) * s > 1480: s -= 1
    s = max(s, 1); a, b, a1, b1 = max(0, x - 14), max(0, y - 14), min(W, x + w + 14), min(H, y + h + 14); c, v = (strip(f, b, a, b1 - b, a1 - a) for f in (MASTER['cure'], folder / 'master.tiff')); mine = lab[b:b1, a:a1] == order[i - 1]
    o = int((odd(v) & ~(cv2.dilate(odd(c).astype(np.uint8), M.disc(3)) > 0) & mine).sum()); f = lambda q: blur(np.sqrt(np.maximum(q[..., 1], 0)), .8) - blur(np.sqrt(np.maximum(q[..., 1], 0)), 1.6); dim = mine & (blur(c.max(2), 2) < .25)
    d = float(np.sqrt((f(v)[dim] ** 2).mean() / max((f(c)[dim] ** 2).mean(), 1e-12))) if dim.sum() > 30 else float('nan'); white = min(max(float(np.quantile(c.max(2), .985)), .01), 1.5)
    t = [cv2.resize(show(q, white), None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST) for q in (c, v, v)]; e = t[2].copy(); cv2.drawContours(e, cv2.findContours(cv2.resize((np.ascontiguousarray(m[b:b1, a:a1]) >= 128).astype(np.uint8), None, fx=s, fy=s, interpolation=cv2.INTER_NEAREST), cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)[0], -1, (255, 60, 255), 1); t[2] = e
    im = np.hstack([np.pad(q, ((0, 0), (0, 2), (0, 0))) for q in t]); line = f'{i}: {int(mid[order[i - 1]][0])},{int(mid[order[i - 1]][1])} {st[order[i - 1], 4]}px odd {o} dim {d:.2f}' + (f' x{s}' if s != S else ''); im = np.pad(im, ((0, 15), (0, max(0, 7 * len(line) - im.shape[1])), (0, 0))); cv2.putText(im, line, (1, im.shape[0] - 4), 0, .36, (255, 255, 255), 1, cv2.LINE_AA)
    hh, ww = im.shape[:2]
    if X + ww > 1500: X, Y, tall = 0, Y + tall + 4, 0
    if Y + hh > 1500: flush(prev)
    page[Y:Y + hh, X:X + ww] = im; X += ww + 8; tall = max(tall, hh); first = first or i; prev = i
flush(prev)
