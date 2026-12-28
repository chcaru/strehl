"""After the small round (ROUND=4). The fallen tops of this file against those of the file before: which are gone, new or changed. The eight discs in numbers: heights at the place, and the highest top added and the deepest
dent made (new less newer final, over the ring) from the middle to 9 px beyond the radius, before and now, so that a rim shows. The two asked places and the five edge lights: the picture itself (light, not over a ring) and over the ring, by colour."""
from base3 import *
a, b = (json.loads((R / q / 'fell-both.json').read_text()) for q in ('out3', 'out4')); g = [[r for r in q if r['zone'] == 'grid'] for q in (a, b)]; key = lambda q: {(r['x'], r['y'], r['c']): r for r in q}; p, q = map(key, g); print('fallen tops not as in the third candidate: before', len(p), 'now', len(q)); print(' gone', [k for k in p if k not in q]); print(' new', [q[k] for k in q if k not in p]); print(' fell more', [(k, p[k]['new'], q[k]['new']) for k in q if k in p and q[k]['new'] < p[k]['new'] - .3])
V = [arr(n) for n in (NEWER, BEFORE, BOTH)]; D = [(2565, 2978, 6), (3919, 5506, 4), (4068, 5270, 3), (2606, 2824, 6), (2496, 4511, 8), (2368, 4507, 6), (3348, 5711, 8), (3110, 5583, 7)]
for x, y, r in D:
    h = r + 16; v = [crop(q_, x, y, h) for q_ in V]; f = [ff(q_) for q_ in v]; i, j = np.mgrid[-h:h + 1, -h:h + 1]; d = np.hypot(i, j); w = (d >= r - 1) & (d <= r + 9); out = []
    for k, n in ((1, 'before'), (2, 'now')): e = f[k] - f[0]; m = np.where(w[..., None], e, 0); t = np.unravel_index(m.argmax(), m.shape); u = np.unravel_index(m.argmin(), m.shape); out.append(f"{n}: rim adds {m[t]:.0f} at {x + t[1] - h},{y + t[0] - h} {'rgb'[t[2]]}, dents {m[u]:.0f} at {x + u[1] - h},{y + u[0] - h} {'rgb'[u[2]]}")
    print(f'{x},{y} r{r} newer {height(V[0], x, y).round().tolist()} now {height(V[2], x, y).round().tolist()} | ' + ' | '.join(out))
print('light itself, then over the ring, newer, before, now')
for x, y in ((2584, 2985), (2583, 2988), (2483, 4504), (2492, 4504), (3115, 5578), (3351, 5704), (4068, 5267), (3356, 5715)): print((x, y), [cv2.blur(crop(q_, x, y, 14), (3, 3))[14, 14].round(0).tolist() for q_ in V], [height(q_, x, y).round(0).tolist() for q_ in V])
json.dump([(2584, 2985), (4068, 5267), (2565, 2978), (3919, 5506), (4068, 5270), (2606, 2824)] + [tuple(p_[0][:2]) for p_ in json.loads((O / 'added.json').read_text())], open(O / 'more.json', 'w'))
