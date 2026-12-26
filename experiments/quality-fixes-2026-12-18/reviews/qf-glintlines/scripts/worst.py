"""Point B: the six worst spots that the guard itself makes: where it brings light back and the picture is further from the sharpest shot with it than without (named.py's list), four on the arm asked for. Columns: the sharpest shot,
layer off, the layer without the guard, with it. Crops of 72 px at 4x. worst.py OUT BASE COUNT"""
import sys; from w import *; from shots import crops; from draw import tone; import cv2
out, base, count = sys.argv[1], sys.argv[2], int(sys.argv[3]); D = json.loads((G/'cols/worse.json').read_text()); L = sorted([(q[0], n, *q[2:5]) for n in D for q in D[n] if q[1] == base], reverse=True); keep = []
for q in L:
    if all(q[1] != p[1] or np.hypot(q[2]-p[2], q[3]-p[3]) > 40 for p in keep): keep.append(q)
keep = keep[:count]; rows = []; C = {n: crops(n, {k: [(x, y) for _, m, x, y, kk in keep if m == n and kk == k] for _, m, _, _, k in keep if m == n}, 36) for n in {q[1] for q in keep}}
for v, n, x, y, k in keep:
    X, Y = corner(WIN[n]); I = {'sharpest shot': C[n][k, x, y]} | {b: np.load(G/f'cols/{n}/{a}.npy', mmap_mode='r')[y-Y-36:y-Y+36, x-X-36:x-X+36] for b, a in (('glint layer off', 'layer-off'), (base, base), (base+' and guard', base+'+guard'))}; g = .45/np.percentile(I[base], 85); line = []; print(round(v, 3), n, x, y, 'shot', k)
    for b, a in I.items():
        u = np.pad(tone(np.array(a), g).repeat(4, 0).repeat(4, 1), ((18, 4), (0, 4), (0, 0))).copy(); cv2.putText(u, f'{n} {x},{y} {b}', (2, 13), 0, .36, (255,)*3, 1, cv2.LINE_AA); line.append(u)
    rows.append(np.hstack(line))
half = (len(rows)+1)//2; a, b = np.vstack(rows[:half]), np.vstack(rows[half:]); b = np.pad(b, ((0, a.shape[0]-b.shape[0]), (0, 0), (0, 0))); cv2.imwrite(out, np.hstack([a, b])[..., ::-1])
