"""Rows for tell5's lines: own plane, glint's plane, off, on, ring; two ticks show the line's ends.  python sheet5.py <window> <out.png> <half> <zoom> <columns> cut | won | i i i"""
import sys, json, pathlib, numpy as np, cv2, bench; from orient import AT
W, out, H, Z, C = sys.argv[1], sys.argv[2], *map(int, sys.argv[3:6]); O = pathlib.Path('G:/strehl-work/qf-review-pitfit/out'); X, Y = AT[W]; T = json.load(open(O / f'{W}-t5.json')); w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / W).wide; V = {n: np.load(O / f'{W}-m-{n}.npy', mmap_mode='r') for n in ('off', 'on', 'ring')}
cut = lambda o, a, b: o['v'][a] >= .5 * o['v']['own'] and o['v'][b] < .5 * o['v'][a]
I = [i for i, o in enumerate(T) if cut(o, 'off', 'on')] if sys.argv[6] == 'cut' else [i for i in sorted(range(len(T)), key=lambda i: -T[i]['s']) if cut(T[i], 'on', 'off') and T[i]['s'] > .25][:int(sys.argv[7])] if sys.argv[6] == 'won' else list(map(int, sys.argv[6:])); need = {}
for i in I: y, x = T[i]['at']; [need.setdefault(T[i][k], []).append((i, k)) for k in ('plane', 'glint')]
P = {}
for q, l in need.items():
    p = np.asarray(w.planes[q])
    for i, k in l: y, x = T[i]['at']; P[i, k] = p[y - H:y + H, x - H:x + H].astype(float)
R = []
for i in I:
    o = T[i]; y, x = o['at']; s = np.s_[y - H:y + H, x - H:x + H]; c = [('%d %s%d' % (i, 'L' if o['sign'] > 0 else 'D', o['plane']), P[i, 'plane']), ('g%d' % o['glint'], P[i, 'glint'])] + [('%s %.2f' % (n, o['v'][n] / o['v']['own']), v[s].astype(float)) for n, v in V.items()]; r = c[2][1]; k = .3 / max(np.median(r[..., 1]), 5); m = np.median(r.reshape(-1, 3), 0); wb = .5 + .5 * m.mean() / np.maximum(m, 1); a = []
    for n, z in c:
        q = np.maximum(z * wb, 0) * k; q = (255 * np.minimum(q / (1 + q) * 1.25, 1) ** (1 / 1.8)).astype(np.uint8).repeat(Z, 0).repeat(Z, 1).copy(); t = o['way'] * np.pi / 24
        for e in (-1, 1): p1, p2 = [(int((H + e * d * np.cos(t)) * Z), int((H + e * d * np.sin(t)) * Z)) for d in (21, 24)]; cv2.line(q, p1, p2, (255, 0, 0), 1)
        q = np.pad(q, ((12, 2), (0, 2), (0, 0))); cv2.putText(q, n, (1, 10), 0, .34, (255, 255, 255), 1); a.append(q)
    R.append(np.pad(np.hstack(a), ((0, 0), (0, 8), (0, 0))))
while len(R) % C: R.append(np.zeros_like(R[0]))
cv2.imwrite(out, np.vstack([np.hstack(R[i:i + C]) for i in range(0, len(R), C)])[..., ::-1])
