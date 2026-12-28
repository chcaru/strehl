"""My direct test of the candidate: at each changed patch the finished newer final and the candidate against the single sharp shot, drawn through the same finish. And the 17 cells with no window: what light is there?"""
from base import *
import os, tempfile, shutil, contextlib, io
L = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-stripes/experiments/quality-fixes-2026-12-18/qf-stripes'); sys.path.insert(0, str(L))
os.environ['REMAKE_WORK'] = str(R / 'tmp'); memguard.limit(4)
import shots as SH; FIN = L.parents[2] / 'finishes/green-scarab-a2'; sys.path.insert(0, str(FIN)); import light as LI, finals as FI
LINE = cv2.imread(str(FIN / 'chosen/outline.png'), 0); SIDE = 1600
cells = json.load(open(A_ / 'out/places.json')); print(len(cells), 'cells')
newer, on, cure = T._Read(MNEW), T._Read(ON), T._Read(PIT); f = np.load(R / 'out/changed.npy', mmap_mode='r'); N, C, O_ = pic(NEW), pic(CAND), pic(CH)
def finished(v, a, b, x, y, s):
    d = pathlib.Path(tempfile.mkdtemp(dir=R / 'tmp')); np.save(d / 'up.npy', v); np.save(d / 'alpha.npy', LINE[b:b + SIDE, a:a + SIDE]); LI.D = str(d).replace('\\', '/') + '/'; q = np.float32(LI.Master().window(y - b, y - b + s, x - a, x - a + s, FI.A)) * 255; shutil.rmtree(d, ignore_errors=True); return q
band = lambda v: cv2.GaussianBlur(v[..., 1], (0, 0), .8) - cv2.GaussianBlur(v[..., 1], (0, 0), 3.)
def alt(v):
    """The strongest step-keeping alternation over the middle 10 px, of either axis, % of the light, on the root."""
    r = (np.maximum(v, 0) / 255) ** 1.1; best = 0
    for k in (0, 1):
        for c in (*np.moveaxis(r, 2, 0), r.mean(2)): h = T._step(c, 0 if k == 1 else 1) * T._turned(k, c.shape); m = len(h) // 2; best = max(best, abs(h[m - 5:m + 5, m - 5:m + 5].mean()) / c[m - 5:m + 5, m - 5:m + 5].mean() * 100)
    return best
MASK = np.load(A_ / 'final/merge/mask.npy', mmap_mode='r'); W = {n: SH.Shots(n) for n in ('scarab-1', 'scarab-2', 'scarab-3')}; pl = {}
for n, s in W.items():
    here = [(x, y) for x, y, _ in cells if s.holds(x, y, 30)]
    with contextlib.redirect_stdout(io.StringIO()): pl.update({p: (n, int(k)) for p, k in zip(here, s.sharp(here) if here else []) if k is not None and p not in pl})
print('cells with a sharp shot', len(pl)); rows, tiles = [], []
for x, y, by in cells:
    X, Y = x + 44, y - 181; s = np.s_[Y - 30:Y + 30, X - 30:X + 30]; n, c, o = (np.float32(v[s]) / 257 for v in (N, C, O_)); m = np.asarray(f[s]) > 0; S = None
    r = lambda q: np.sqrt(np.maximum(q, 0)); lt = {k: r(np.asarray(v.cut(x - 14, y - 14, 28, 28), np.float32)) for k, v in (('new', newer), ('on', on), ('cure', cure))}
    lev = [float(np.abs(cv2.GaussianBlur(lt['on'], (0, 0), 3) - cv2.GaussianBlur(lt[k], (0, 0), 3)).mean() / lt[k].mean() * 100) for k in ('new', 'cure')]
    row = dict(x=X, y=Y, by=by, px=int(m.sum()), alt=[alt(n), alt(c)], level=lev, moved=float(np.abs(n - c).max(2)[m].mean()), most=float(np.abs(n - c)[m].max()), lum=float((c - n)[m].mean()), fine=[float(np.std(band(v)[m])) for v in (n, c)])
    if (x, y) in pl:
        w, k = pl[(x, y)]; a, b = int(np.clip((x - SIDE // 2) // 8 * 8, 0, 6336 - SIDE)), int(np.clip((y - SIDE // 2) // 8 * 8, 0, 9504 - SIDE)); base = np.array(newer.cut(a, b, SIDE, SIDE), np.float32); q = W[w].cut(k, x - 30, y - 30, 60, 60)
        base[y - 30 - b:y + 30 - b, x - 30 - a:x + 30 - a] = q; S = finished(base, a, b, x - 30, y - 30, 60)
        pm = np.asarray(MASK[y - 30:y + 30, x - 30:x + 30], np.float32)[..., None] / 255; org = np.array(newer.cut(a, b, SIDE, SIDE), np.float32); q2 = np.s_[y - 30 - b:y + 30 - b, x - 30 - a:x + 30 - a]; made = {}
        for i, (by_, dx) in {'own': (1., 0), '+8 %': (1.08, 0), '-8 %': (.92, 0), '1 px off': (1., 1)}.items(): z = org.copy(); z[q2] += (np.float32(on.cut(x - 30 + dx, y - 30, 60, 60)) * by_ - z[q2]) * pm; made[i] = finished(z, a, b, x - 30, y - 30, 60)
        row['trials'] = {i: float(np.sqrt(((cv2.GaussianBlur(v, (0, 0), 1.) - cv2.GaussianBlur(S, (0, 0), 1.))[m] ** 2).mean())) for i, v in made.items()}; row['slum'] = [float((S - n)[m].mean()), float((S - c)[m].mean())]; u = {'s': S, 'n': n, 'c': c}; bl = {i: cv2.GaussianBlur(v, (0, 0), 1.) for i, v in u.items()}
        off = [float(np.sqrt(((bl[i] - bl['s'])[m] ** 2).mean())) for i in 'nc']; bb = {i: band(v)[m] for i, v in u.items()}; like = [float((bb[i] * bb['s']).sum() / np.sqrt((bb[i] ** 2).sum() * (bb['s'] ** 2).sum())) for i in 'nc']; row.update(off=off, like=like, alts=alt(S), w=w)
    rows.append(row); 0 and print({k: ([round(z, 2) for z in v] if isinstance(v, list) else round(v, 2) if isinstance(v, float) else v) for k, v in row.items()}, flush=True)
    if not any(abs(X - t[0]) < 14 and abs(Y - t[1]) < 14 for t in tiles):
        big = lambda v: cv2.resize(np.uint8(np.clip(v, 0, 255)), None, fx=5, fy=5, interpolation=cv2.INTER_NEAREST); t = np.hstack([np.pad(big(v[5:55, 5:55]), ((20, 2), (1, 1), (0, 0))) for v in (o, n, c, S if S is not None else np.zeros_like(n))]); cv2.putText(t, f'{X},{Y} chosen | newer | candidate | shot', (4, 14), 0, .45, (255,) * 3, 1, cv2.LINE_AA); tiles.append((X, Y, t))
json.dump(rows, open(R / 'out/direct.json', 'w'), default=float)
for i in range(0, len(tiles), 6): t = [q[2] for q in tiles[i:i + 6]]; t += [np.zeros_like(t[0])] * (len(t) % 2); cv2.imwrite(str(R / f'out/direct-{i // 6}.png'), np.vstack([np.hstack(t[j:j + 2]) for j in range(0, len(t), 2)])[..., ::-1])
g = [r for r in rows if 'off' in r]; u = [r for r in rows if 'off' not in r]; md = lambda q, k, i=None: round(float(np.median([r[k] if i is None else r[k][i] for r in q])), 2)
print(len(g), 'with a shot: off the shot', md(g, 'off', 0), '->', md(g, 'off', 1), 'nearer at', sum(r['off'][1] < r['off'][0] for r in g), '| controls', {i: (round(float(np.median([r['trials'][i] for r in g])), 2), sum(r['trials'][i] < r['off'][0] for r in g)) for i in g[0]['trials']}, '| shot less newer, less candidate, mean light', md(g, 'slum', 0), md(g, 'slum', 1), '; likeness', md(g, 'like', 0), '->', md(g, 'like', 1), 'better at', sum(r['like'][1] > r['like'][0] for r in g), '; alternation newer', md(g, 'alt', 0), 'candidate', md(g, 'alt', 1), 'shot', md(g, 'alts'))
for l, q in (('with', g), ('without', u)): print(l, len(q), 'level of the second render against newer', md(q, 'level', 0), 'and cure', md(q, 'level', 1), 'most', max(r['level'][1] for r in q), '; alternation', md(q, 'alt', 0), '->', md(q, 'alt', 1), '; fine drawing', md(q, 'fine', 0), '->', md(q, 'fine', 1), '; mean step', md(q, 'moved'), 'light', md(q, 'lum'))
