"""The mask on the kept windows, with the inputs that must fail: python -B check.py <window> ..."""
from base import *
import mask as M

NAMED = {'scarab-3': {'a hair that `on` turns violet': (3185, 2315, 30), 'false patch': (3832, 2517, 20), 'false patch a': (4267, 2700, 30), 'false patch b': (3471, 2563, 20), 'false patch c': (3972, 2460, 20)},
         'scarab-1': {'false patch d': (4328, 5297, 20), 'false patch e': (4520, 4609, 20)}, 'scarab-2': {'false patch f': (2162, 3120, 20)}}
for name in sys.argv[1:]:
    full = window(name); w = arms.place(name, 256); (X, Y), (x0, y0) = full.where(0, 0), w.where(0, 0); h, wd = w.shape
    on = np.load(G / 'out' / f'{ON}-{name}.npy'); cure = strip(MASTER['cure'], y0, x0, h, wd); m, glint, part, seed = M.rule(on, cure, parts=True); mix = M.mix(on, cure, m)
    hard = (m > .5).astype(np.uint8)
    print(f'## {name}: glint px {glint.mean():.2%}; the mask covers {m.mean():.2%} of the place in {cv2.connectedComponents(hard)[0] - 1} pieces; {np.mean(m > 0):.2%} is touched')
    # 1. nothing where nothing is
    print('  must be empty: the cure laid on itself', float(M.rule(cure, cure).sum()), '| `on` on itself', float(M.rule(on, on).sum()), end=' | ')
    n = 256; none = [(y, x) for y in range(0, h - n + 1, 64) for x in range(0, wd - n + 1, 64) if not glint[y:y + n, x:x + n].any()]
    for y, x in none[:1] + none[-1:]:
        print(f'no glint at {x + x0},{y + y0}: {float(M.rule(on[y:y + n, x:x + n], cure[y:y + n, x:x + n]).sum())} (the two part there by up to {part[y:y + n, x:x + n].max():.2f})', end=' | ')
    k = on * 1.; k[..., :] = np.minimum(on, .4); q = np.minimum(cure, .4); print('all glints cut to 0.4:', float(M.rule(k, q).sum()))
    # 2. the named places
    wide = cv2.dilate((part > M.PART / 4).astype(np.uint8), M.disc(M.EDGE))
    for what, (x, y, r) in NAMED[name].items():
        s = np.s_[y - y0 - r:y - y0 + r, x - x0 - r:x - x0 + r]; print(f'  {what} {x},{y}: the mask covers {m[s].mean():.1%}; a mask of all that differs would cover {wide[s].mean():.0%}')
    # 3. the edge: what does it step by? `seam` in the camera's green, glints let in, against `on` everywhere and the cure everywhere
    cam = lambda v: v @ M.CAMERA * 14848
    for label, light, ref in (('the mix', mix, on), ('the mix', mix, cure), ('PLANTED: `on` 8 % brighter', M.mix(on * 1.08, cure, m), on), ('PLANTED: `on` 25 % brighter', M.mix(on * 1.25, cure, m), on)):
        z = bench.seam(cam(light), m, cam(ref), glint=1e9); st, be = np.abs(np.asarray(z.step)), np.abs(np.asarray(z.beside))
        print(f'  seam, {label} against {"`on`" if ref is on else "the cure"}: {z.arcs} pieces, step middle {np.median(st):.3f}, 9 of 10 under {np.quantile(st, .9):.3f}; beside {np.median(be):.3f}, {np.quantile(be, .9):.3f}')
    root = lambda v: np.sqrt(np.clip(v, 0, 1)); edge = (m > .3) & (m < .7); d = blur(np.abs(root(on) - root(cure)).max(2), .7)
    print(f'  how far the two renders part, in the root of the light: on the edge middle {np.median(d[edge]):.3f}, 9 of 10 under {np.quantile(d[edge], .9):.3f}; inside {np.median(d[m > .95]):.3f}, {np.quantile(d[m > .95], .9):.3f}')
    dd = np.where(edge, d, 0); worst = []
    for _ in range(6):
        i, j = np.unravel_index(dd.argmax(), dd.shape); worst.append((int(j + x0), int(i + y0), round(float(dd[i, j]), 2))); dd[max(0, i - 60):i + 60, max(0, j - 60):j + 60] = 0
    print('  worst of the edge:', worst)
    # 4. against the two sharp shots: cells of the diagnosis
    c = Cells(full); s = shots(name); bend = J._steady(full); a, b = np.array(s['a']), np.array(s['b']); th, p = s['through'], s['pair']; i, j = np.indices(p.shape)
    side = lambda d: np.where((p + d >= 0) & (p + d < len(th)), th[np.clip(p + d, 0, len(th) - 1), i, j], 0) / np.maximum(s['best'], 1e-9)
    use = s['real'] & s['inside'] & (np.maximum(side(-10), side(10)) < .25)
    lay = lambda v: arms.full(name, np.asarray(v, np.float32), w); green = lambda v: np.nan_to_num(bend(np.maximum(lay(cam(v)[..., 1]), 0)))
    hot, cover = c.mean(np.nan_to_num(lay(glint.astype(np.float32)))) > 0, c.mean(np.nan_to_num(lay(m)))
    groups = {'with glints': use & hot, 'without': use & ~hot, 'cells the mask touches': use & (cover > .02), 'cells it leaves': use & (cover == 0)}
    moved = np.roll(m, (200, 200), (0, 1)); mean = (a + b) / 2; print('  cells: ' + ', '.join(f'{k} {int(v.sum())}' for k, v in groups.items()) + '. Distance from the shots in noises, middle and mean; strength of 1 to 2 and 2 to 4, all together')
    was = np.load(G / 'out' / f'on-{name}.npy'); mw = M.rule(was, cure); print(f'  the mask of `on` alone: {mw.mean():.2%} of the place; it and this one part in {np.mean((mw > .5) != (m > .5)):.3%}')
    for label, v in {'cure': cure, '`on` alone': was, 'mix of `on` alone': M.mix(was, cure, mw), 'on, whole': on, 'mix': mix, 'mask moved by 200 px': M.mix(on, cure, moved)}.items():
        q = green(v); t = strength(q, a, b, c); e = np.sqrt(c.mean((q - mean) ** 2))
        print(f'  {label:<22}' + ' | '.join(f'{np.median(e[u]):6.2f} {e[u].mean():6.2f}  {kept(t, u, "1 to 2")[1]:.2f} {kept(t, u, "2 to 4")[1]:.2f}' for u in groups.values()), flush=True)
    np.save(G / 'out' / f'mask-{ON}-{name}.npy', m)
