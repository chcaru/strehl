"""The shots at the discs through the WHOLE finish: the glint layer, the restoration (the kept program's own `finish`, on the card, under a ticket) and the look's last row. Up to 12 shots a place: the sharpest at the disc, the sharpest round it, the one that fits
the ring best and those 4 and 8 planes to each side, the mend's own. Discs that lie near one another share a patch and a shot. `finer` as an argument: the planes next to the best. Goes on where it stood; stops where a quiet flag stands. No fold. The outer 256 px of a window are refused by `finish`: discs there are listed."""
import sys, os; sys.path[:0] = [r'C:\strehl-scratch\impl\root', 'C:/strehl-scratch/impl/wt/qf-mends2-near2/scripts']; import memguard; memguard.limit(2.5); sys.dont_write_bytecode = True
os.environ.update(BENCH_LOCKS=r'C:\strehl-scratch\impl\locks', BENCH_LANE='qf-review-mends2', STREHL_DECODE_THREADS='4', STREHL_READ_AHEAD_MB='2048', STREHL_PYRAMID_WORKERS='2')
import json, pathlib, numpy as np
from bench import stack, through, window, finish, render
G = pathlib.Path('G:/strehl-work'); A = G / 'qf-mends/out'; O = G / 'qf-review-mends2/out/s'; D = json.load(open(O / 'discs2.json')); RING = {r['q']: r for r in json.load(open(O / 'ring.json'))}; W = {'one': 'scarab', 'two': '300be2a2eb35247acef07706', 'three': '0d51e8906c6fe35784abf9c0'}; Y = 181; H = 34; P = 26
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}; NUMBERS = G / 'tb3-window/store3' / W['three'] / 'finish.json'
def opened(n):
    w = window(G / 'tb3-window/store3' / W[n]).wide; x, y, a, b = w._rect; WW, HH = w._size; l, t, r, u = (256 if x else 0), (256 if y else 0), (256 if x + a < WW else 0), (256 if y + b < HH else 0); w._place = [x + l, y + t, a - l - r, b - t - u]; return w
ws = {n: opened(n) for n in W}; inn = lambda n, d: (lambda a, b, h, v: a + P <= d['x'] < a + v - P and b + P <= d['y'] < b + h - P)(*ws[n].where(0, 0), *ws[n].shape); can = []; mends = {n: json.loads((A / f'mends-{n}-chosen.json').read_text())['rows'] for n in W}
for q in RING:
    d = D[q]; n = d['win'][-1]; n = n if inn(n, d) else next((m for m in d['win'] if inn(m, d)), None)
    if n is None: print('in the outer 256 px, not asked:', d['kind'], d['x'], d['y']); continue
    d['w'] = n; can.append(q)
group = {q: q for q in can}
for a in can:
    for b in can:
        if D[a]['w'] == D[b]['w'] and max(abs(D[a]['x'] - D[b]['x']), abs(D[a]['y'] - D[b]['y'])) < 2 * P + 50: g, h = group[a], group[b]; group = {k: (g if v == h else v) for k, v in group.items()}
sets = {}
for g in sorted(set(group.values())):
    m = [q for q in can if group[q] == g]; num = list(ws[D[g]['w']].numbers); c = []
    for q in m:
        d = D[q]; r0 = RING[q]['ring'][0]['plane']; own = [min(mends[d['w']], key=lambda r: np.hypot(r['x'] - d['x'], r['y'] - d['y']))['shot']] if d['kind'] == 'MEND' else []; c += [own + [r0, d['tops'][0], d['wide'], r0 - 4, r0 + 4, r0 - 8, r0 + 8, d['tops'][0] - 3, d['tops'][0] + 3]]
    flat = [int(p) for row in zip(*[x + [x[0]] * (max(map(len, c)) - len(x)) for x in c]) for p in row]; s = []
    for p in flat:
        if p in num and all(abs(p - z) > 1 for z in s): s.append(p)
    sets[g] = (m, s[:12])
    if len(sys.argv) > 1:                                                      # `finer`: one and two planes to each side of the best of every disc of the place
        best = {x['q']: x['plane'] for x in json.load(open(O / 'verdict.json'))}; f = []
        for k in (1, -1, 2, -2, 3, -3):
            for q in m:
                if best[q] + k in num and best[q] + k not in f and not (O / f'fs-{best[q] + k}-{q}.npy').exists(): f.append(best[q] + k)
        sets[g] = (m, f[:7])
print('places', len(sets), 'discs', len(can), {str([(D[q]['x'], D[q]['y']) for q in m]): s for m, s in sets.values()}, flush=True); json.dump({str(q): D[q]['w'] for q in can}, open(O / 'can.json', 'w'))
S = stack(str(G / 'qf-scarabglints/mixed-final/master.tiff')); said = json.loads((G / 'qf-scarabglints/final/answers.json').read_text('utf-8'))
try: t = through('green-scarab-a2', on=S)
except Exception: t = through('green-scarab-a2', on=S, **said)
for k in range(12):
    todo = {g: (m, s[k]) for g, (m, s) in sets.items() if len(s) > k and not all((O / f'fs-{s[k]}-{q}.npy').exists() for q in m)}
    if not todo: continue
    parts = []
    for n, w in ws.items():
        mine = [(m, p) for g, (m, p) in todo.items() if D[g]['w'] == n]
        if not mine: continue
        x0, y0 = w.where(0, 0); v = np.array(np.load(A / f'base-{n}.npy', mmap_mode='r'), np.float32); mask = np.zeros(w.shape, np.float32); num = list(w.numbers)
        for m, p in mine:
            for q in m: d = D[q]; nn = json.load(open(O / f"num-{d['win'][-1]}.json")); z = np.load(O / f'pl-{q}.npy', mmap_mode='r')[nn.index(p)][H - P:H + P + 1, H - P:H + P + 1]; s = np.s_[d['y'] - y0 - P:d['y'] - y0 + P + 1, d['x'] - x0 - P:d['x'] - x0 + P + 1]; v[s] = z; mask[s] = 1
        if os.path.exists(r'C:\strehl-scratch\impl\locks\quiet.flag'): sys.exit('the quiet flag stands: stopped here, nothing started')
        with render.held('qf-review-mends2 finish', need=14): a = finish(w, AFTER, light=v, measured=NUMBERS, camera=None if w.about.get('noise') else 'ILCE-7CR:100', filled_by=w.build)
        parts.append((y0, x0, np.asarray(a.light, np.float32), mask))
    c, _ = t.run(parts)
    for m, p in todo.values():
        for q in m: d = D[q]; np.save(O / f'fs-{p}-{q}.npy', np.array(c[d['y'] - Y - H:d['y'] - Y + H + 1, d['x'] - H:d['x'] + H + 1]))
    print('round', k, 'places', len(todo), flush=True)
print('done')
