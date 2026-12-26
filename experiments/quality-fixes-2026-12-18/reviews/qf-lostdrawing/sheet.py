"""F. Tall sheets for a phone, 1,224 px wide: one single sharp shot / today / two reads with haze, finished previews through Develop. One framing and one display across a row.
    python -B sheet.py <subject> <out.png> "x,y=title=displays" ... "full:x,y=title=displays"     displays: n as developed, b 2 stops brighter
The shot: the engine's finish of the kept plane if out/<subject>/shots holds it, else the kept plane in the picture's colours, not sharpened; the sheet says which."""
from blind import *
import textwrap
n, out, *Q = sys.argv[1:]; S = photograph(n); x0, y0, *_ = frame(n); X, Y = x0 + OFF, y0 + OFF; WIDE, G, H, Z_ = 1224, 12, 50, 4; want = {(x, y): k for x, y, k in json.loads((OUT / 'want.json').read_text())[n]}
def say(im, t, x, y, s=.62, c=(255, 255, 255), k=1): cv2.putText(im, t, (x, y), 0, s, c, k, cv2.LINE_AA)
def text(t, size, step, col, k, top=0, wide=64):
    L_ = textwrap.wrap(t, wide); im = np.zeros((top + step * len(L_) + 10, WIDE, 3), 'u1'); [say(im, l, 6, top + 26 + step * i, size, col, k) for i, l in enumerate(L_)]; return im
def part(a, t, x, y, h, v=0): v = v or h; return np.asarray(seen(n, a, t)[y - Y - v:y - Y + v, x - X - h:x - X + h])
EV = {'n': 'as Strehl develops it', 'b': 'the same, 2 stops brighter'}; rows, whole = [], []; at = [tuple(map(int, q.split('=')[0].split(','))) for q in Q if not q.startswith('full')]
raw = [p for p in at if not (OUT / n / 'shots' / ('%d-%d.npz' % p)).exists()]; sh = shots(n, S, raw, H, 'nb', [want[p] for p in raw])[0] if raw else {}
def shot(x, y, t):
    if (x, y) in sh: return sh[x, y][t]
    z = np.load(OUT / n / 'shots' / ('%d-%d.npz' % (x, y))); return drawn(S, x - 80, y - 80, np.ascontiguousarray(z['cut']), (x - H, y - H, 2 * H, 2 * H), OWN[n] + TONES[t])
i = 0
for q in Q:
    p, title, show = q.split('='); full = p.startswith('full:'); x, y = map(int, p.replace('full:', '').split(','))
    if not full: i += 1; title = '%d. %s' % (i, title)
    rows.append(text(title, .95, 36, (110, 210, 245), 2)); names = (('one single shot' if 'black ground' in title else 'one single shot, in focus'), 'today', 'the cure') if not full else ('today', 'the cure'); w = (WIDE - G * (len(names) - 1)) // len(names)
    for d in show:
        im = np.zeros((52, WIDE, 3), 'u1'); say(im, EV[d], 6, 20, .58, (170, 170, 170)); [say(im, t, 6 + j * (w + G), 44, .68) for j, t in enumerate(names)]; rows.append(im)
        c = [part(a, d, x, y, w // 2, 190) for a in ('today', 'pits')] if full else [v.repeat(Z_, 0).repeat(Z_, 1) for v in (shot(x, y, d), part('today', d, x, y, H), part('pits', d, x, y, H))]
        b = np.zeros((c[0].shape[0], WIDE, 3), 'u1'); [b.__setitem__((slice(None), slice(j * (w + G), j * (w + G) + v.shape[1])), v) for j, v in enumerate(c)]; rows.append(b)
    rows.append(np.zeros((30, WIDE, 3), 'u1'))
rows.append(text('Previews of these places from kept shots, not whole pictures. Each small picture is 100 x 100 px, drawn 4 times larger. The single shot is %s.' % ('one plane of the stack, not sharpened' if raw else 'one plane of the stack, sharpened as the picture is'), .58, 24, (170, 170, 170), 1, wide=110))
im = np.vstack(rows); cv2.imwrite(out, im[..., ::-1], [16, 9]); print(out, im.shape, os.path.getsize(out) // 1000, 'kB; shots not finished:', len(raw))
