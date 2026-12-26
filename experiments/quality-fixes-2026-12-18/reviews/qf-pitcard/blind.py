"""(d) The blind look: today and the card's arm (dragonfly, scarab: the form; beetle: from 1), both finished and developed, in a hidden order beside one sharp shot.
THE RULE, written before any place was drawn; seed 977; 24 a subject, 500 px or more inside the cut, 90 px apart, 150 px or more from my 36 earlier places:
 6 lost cells of extent.py;  4 cells of cost.py too light under the cure and not today (else the 12 with the greatest rise);  6 where the two differ as shown by 20 of 255, 25 px or more joined;
 3 brightest px of a cell, from the brightest tenth of cells;  3 real cells that are not lost;  2 of the 40 flattest dark cells. A kind that runs short is said and filled from "differ".
Checks, three a subject: two places again in the other order, one with today on both sides.
   python -B blind.py make | tell answers.json"""
from lib import *
from scipy import ndimage as nd
HALF, ZOOM = 45, 3
def best_plane(n, at):
    """The plane with the most drawing shared with the next, in 49 px round each place."""
    x0, y0, *_ = frame(n); N = len(numbers(n)); E = np.zeros((N - 1, len(at))); last = None; gb = lambda a, s: cv2.GaussianBlur(a, (0, 0), s)
    for k in range(N):
        g = plane(n, k, (1,))[..., 0]; b = []
        for x, y in at: c = g[y - y0 - 34:y - y0 + 34, x - x0 - 34:x - x0 + 34].copy(); c = np.sqrt(np.maximum(c, 0) + 4.4); b.append((gb(c, .8) - gb(c, 2.5))[10:-10, 10:-10])
        if last is not None: E[k - 1] = [(p * q).mean() for p, q in zip(b, last)]
        last = b
    return E.argmax(0)
def shots(n, S, at, half, tones, planes=None):
    """{(x, y): {tone: picture}} of the sharp kept plane, through the colour matrix and Develop; and the planes' indices."""
    x0, y0, *_ = frame(n); k = best_plane(n, at) if planes is None else planes; out = {}; M = matrix(n)
    for q in sorted(set(int(v) for v in k)):
        p = plane(n, q)
        for (x, y), kk in zip(at, k):
            if kk == q: m = half + 8; c = np.ascontiguousarray(p[y - y0 - m:y - y0 + m, x - x0 - m:x - x0 + m] @ M); out[x, y] = {t: drawn(S, x - m, y - m, c, (x - half, y - half, 2 * half, 2 * half), OWN[n] + TONES[t]) for t in tones}
    return out, k
if __name__ == '__main__':
    if sys.argv[1] == 'make':
        r = np.random.default_rng(977); key, cells = [], []; old = json.loads((ME / 'apart/old-key.json').read_text())
        for n in SUBJECTS:
            e_ = '-1' if n == 'beetle' else ''; z, c = np.load(OUT / n / ('extent%s.npz' % e_)), np.load(OUT / n / ('cost%s.npz' % e_)); was = [(o['x'], o['y']) for o in old if o['subject'] == n]; x0, y0, WW, HH = frame(n); X0, Y0 = x0 + OFF, y0 + OFF; got = []; ins = z['inside']; R = z['real'] & ins; xy = lambda m: [(int(z['x'][i, j]), int(z['y'][i, j])) for i, j in np.argwhere(m)]
            def draw(pool, k, kind):
                m = 0
                for i in r.permutation(len(pool)):
                    p = pool[i]
                    if m < k and min(p[0] - x0, p[1] - y0, x0 + WW - p[0], y0 + HH - p[1]) >= 500 and all(np.hypot(p[0] - q[0], p[1] - q[1]) >= 90 for q in got) and all(np.hypot(p[0] - q[0], p[1] - q[1]) >= 150 for q in was): got.append((*p, kind)); m += 1
                print(n, kind, len(pool), 'to draw from, drew', m)
            draw(xy(R & (z['today'] < .5)), 6, 'lost'); new = ins & z['strong'] & (c['pits_o'] > .15) & (c['today_o'] <= .15); rise = np.where(ins & z['strong'], c['pits_o'] - c['today_o'], -9)
            draw(xy(new) if new.sum() >= 2 else xy(rise >= np.sort(rise.ravel())[-12]), 4, 'veil')
            d = np.max([np.abs(np.asarray(seen(n, 'today', t)).astype('i2') - seen(n, 'card', t)).max(2) for t in TONES], 0); m = d >= 20; lab, k = nd.label(m, np.ones((3, 3))); size = nd.sum_labels(m, lab, np.arange(k + 1)); lab, k = nd.label((size >= 25)[lab] & m, np.ones((3, 3)))
            pool = [(int(q[1]) + X0, int(q[0]) + Y0) for q in nd.maximum_position(nd.uniform_filter(d.astype('f4'), 7), lab, range(1, k + 1))]; draw(pool, 6, 'differ')
            g = np.asarray(arm(n, 'today')[..., 1]); h_, w_ = g.shape[0] // 40, g.shape[1] // 40; b = g[:h_ * 40, :w_ * 40].reshape(h_, 40, w_, 40).swapaxes(1, 2).reshape(h_, w_, -1); t, a = b.max(-1), b.argmax(-1)
            draw([(X0 + j * 40 + int(a[i, j]) % 40, Y0 + i * 40 + int(a[i, j]) // 40) for i, j in np.argwhere(t >= np.quantile(t, .9))], 3, 'glint'); draw(xy(R & (z['today'] >= .5)), 3, 'not lost')
            dk = ins & (np.median(z['light'], 0) < 60); v = np.where(dk, z['top'], np.inf); draw(xy(v <= np.sort(v.ravel())[39]), 2, 'dark'); draw(pool, 24 - len(got), 'differ'); print(n, 'places', len(got))
            S = photograph(n); sh, pl = shots(n, S, [q[:2] for q in got], HALF, 'nb'); i, i2, j = r.permutation(len(got))[:3]; order = [(*q, int(r.integers(2))) for q in got]; order += [(*got[i][:2], 'again', 1 - order[i][3]), (*got[i2][:2], 'again', 1 - order[i2][3]), (*got[j][:2], 'same', 0)]
            for x, y, kind, f in order:
                two = ['today', 'today'] if kind == 'same' else [['today', 'card'], ['card', 'today']][f]; rows = []
                for t in 'nb': rows.append(np.hstack([np.pad(v.repeat(ZOOM, 0).repeat(ZOOM, 1), ((0, 4), (0, 4), (0, 0))) for v in [sh[x, y][t]] + [np.asarray(seen(n, a_, t)[y - Y0 - HALF:y - Y0 + HALF, x - X0 - HALF:x - X0 + HALF]) for a_ in two]]))
                k = len(key) + 1; im = np.vstack(rows); hd = np.zeros((22, im.shape[1], 3), 'u1'); [cv2.putText(hd, s, (6 + 274 * q, 16), 0, .5, (255, 255, 0), 1, 16) for q, s in enumerate(('%d  one shot' % k, 'A', 'B'))]; cells.append(np.pad(np.vstack([hd, im]), ((0, 10), (0, 12), (0, 0)), constant_values=90)); key.append(dict(n=k, subject=n, x=x, y=y, kind=kind, two=two, plane=int(pl[[q[:2] for q in got].index((x, y))])))
        mix = r.permutation(len(cells)); blank = np.full_like(cells[0], 90)
        for i in range(0, len(mix), 4): c = [cells[j] for j in mix[i:i + 4]]; c += [blank] * (4 - len(c)); cv2.imwrite(str(ME / ('blind/sheet-%02d.png' % (i // 4 + 1))), np.vstack([np.hstack(c[:2]), np.hstack(c[2:])])[..., ::-1])
        (ME / 'apart/key.json').write_text(json.dumps(key, indent=0, default=int)); print(len(key), 'places', cells[0].shape)
    else:
        key = json.loads((ME / 'apart/key.json').read_text()); an = json.loads(pathlib.Path(sys.argv[2]).read_text()); T = {}
        for k in key:
            b, why = an[str(k['n'])]; who = 'alike' if b == '-' else k['two']['AB'.index(b)]; print('%2d %-9s %d,%d %-8s plane %d: %-6s %s' % (k['n'], k['subject'], k['x'], k['y'], k['kind'], k['plane'], who, why))
            if k['kind'] in ('again', 'same'): continue
            for g in (k['kind'], 'ALL'): T.setdefault((k['subject'], g), dict(card=0, alike=0, today=0))[who] += 1
        for q, t in sorted(T.items()): print(*q, t)
