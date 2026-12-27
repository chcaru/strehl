"""Point 2: what the mask takes, held against the SHOTS and not against the two merges; what it misses; what of the gain stays."""
from grid import *
np.random.seed(3)
CAM = lambda v: v @ M.CAMERA * 14848
for name in NAMES:
    w, (x0, y0), on, cure = his(name); h, wd = w.shape; m, glint, part, seed = M.rule(on, cure, parts=True); mix = M.mix(on, cure, m); top = np.load(R / 'out' / f'top-{name}.npy')
    np.save(R / 'out' / f'mask-{name}.npy', m); np.save(R / 'out' / f'mix-{name}.npy', mix)
    print(f'## {name}: touched {np.mean(m > 0):.2%}, over a half {np.mean(m > .5):.2%}')
    # a. tiles where no SHOT has a glint: every one of them
    t = 96; ny, nx = h // t, wd // t; tile = lambda a: a[:ny * t, :nx * t].reshape(ny, t, nx, t)
    none = tile(top).max((1, 3)) < .6; hit = tile(m).max((1, 3)) > 0; print(f'  tiles of {t} px where no shot reaches .6: {none.sum()}; the mask touches {int((none & hit).sum())} of them', end='')
    print('  at', [(int(x * t + t // 2 + x0), int(y * t + t // 2 + y0)) for y, x in zip(*np.nonzero(none & hit))][:6])
    # b. mask px far from any glint of the shots
    for lim in (.6, 1.):
        d = cv2.distanceTransform((top <= lim).astype(np.uint8), cv2.DIST_L2, 5); q = m > .5; print(f'  mask px farther than 5, 12, 24 px from a px that a shot holds over {lim}: ' + ', '.join(f'{np.mean(d[q] > r):.2%}' for r in (5, 12, 24)))
    # c. each piece: does a shot have a glint there?
    n, lab, st, mid = cv2.connectedComponentsWithStats((m > .5).astype(np.uint8)); pk = [float(top[lab == k].max()) for k in range(1, n)]
    odd = [k for k in range(1, n) if pk[k - 1] < 1.]; print(f'  pieces {n - 1}; with no clipped px in any shot {len(odd)}: ' + '; '.join(f'{int(mid[k][0] + x0)},{int(mid[k][1] + y0)} ({st[k, 4]} px, {pk[k - 1]:.2f})' for k in odd[:8]))
    # d. where does the mask bring harm? steady green against the mean of the two sharp shots, px by px, over 5 px
    d = np.load(R / f'out/pairs-{name}.npz'); g = Grid(name, 512); wi = wide(name); ox, oy = wi.where(0, 0); bend = J._steady(w); n_ = len(d['pair'])
    E = {k: bend(np.maximum(CAM(v)[..., 1], 0)) for k, v in (('cure', cure), ('on', on), ('mix', mix))}
    ref = np.full((h, wd), np.nan, np.float32); real = (d['best'] > .5) & (d['alike'] > .9); i = np.arange(g.n)
    for k in np.flatnonzero(real):
        y, x = g.Y[k] - y0 - 20, g.X[k] - x0 - 20
        if 0 <= y and y + 40 <= h and 0 <= x and x + 40 <= wd: ref[y:y + 40, x:x + 40] = ((d['p_a'][k] + d['p_b'][k]) / 2)[12:52, 12:52]
    ok = np.isfinite(ref); r0 = np.nan_to_num(ref); wt = blur(ok.astype(np.float32), 3)
    D = {k: np.sqrt(blur(np.where(ok, (v - r0) ** 2, 0), 3) / np.maximum(wt, .2)) for k, v in E.items()}; q = (m > .5) & ok
    near, far = q & (D['on'] < .8 * D['cure']) & (D['cure'] - D['on'] > 1), q & (D['on'] > 1.25 * D['cure']) & (D['on'] - D['cure'] > 1)
    print(f'  mask px judged {q.sum()}: `on` nearer the two shots {near.sum() / q.sum():.1%}, farther {far.sum() / q.sum():.1%}')
    z = np.where(far, D['on'] - D['cure'], 0).astype(np.float32); z = blur(z, 3); worst = []
    for _ in range(8):
        a, b = np.unravel_index(z.argmax(), z.shape); worst.append((int(b + x0), int(a + y0), round(float(D['cure'][a, b]), 1), round(float(D['on'][a, b]), 1))); z[max(a - 40, 0):a + 40, max(b - 40, 0):b + 40] = 0
    print('   farthest, inside: x, y, cure, on:', worst)
    miss = ok & (m == 0) & (D['on'] < .8 * D['cure']) & (D['cure'] - D['on'] > 1); z = blur(np.where(miss, D['cure'] - D['on'], 0).astype(np.float32), 5); lost = []
    for _ in range(8):
        a, b = np.unravel_index(z.argmax(), z.shape); lost.append((int(b + x0), int(a + y0), round(float(D['cure'][a, b]), 1), round(float(D['on'][a, b]), 1))); z[max(a - 40, 0):a + 40, max(b - 40, 0):b + 40] = 0
    print('   missed most: x, y, cure, on:', lost)
    # e. the reviewed measure, cell by cell: how much of the gain is still there
    s = np.s_[12:52, 12:52]; e = {}
    for k, v in E.items():
        sq = g.cut(np.nan_to_num(over(name, v, w))); e[k] = np.sqrt(((sq[:, 12:52, 12:52] - ((d['p_a'] + d['p_b']) / 2)[:, 12:52, 12:52]) ** 2).mean((1, 2)))
        if k == 'cure': P = {}
        P[k] = spectra(sq)
    cov = g.cut(np.nan_to_num(over(name, m, w)))[:, 12:52, 12:52].mean((1, 2)); clip = np.maximum(d['clip'][d['pair'], i], d['clip'][d['pair'] + 1, i]) > 0; use = real & (d['rim'] < .25)
    SA, SB = spectra(d['p_a']), spectra(d['p_b'])
    up = np.maximum(e['cure'] ** 2 - e['on'] ** 2, 0) * 1.; kept = np.minimum(np.maximum(e['cure'] ** 2 - e['mix'] ** 2, 0), up)
    for lab_, u in (('clipped cells', use & clip), ('all cells', use)):
        b = u & (e['cure'] - e['on'] > .25 * 1) & (e['on'] < .9 * e['cure']); print(f'  {lab_} {u.sum()}: `on` nearer by over a tenth in {b.sum()}; of these the mask touches (over 2 %) {(b & (cov > .02)).sum()}, leaves {(b & (cov == 0)).sum()}; of the gain in squared distance the mix keeps {kept[u].sum() / max(up[u].sum(), 1e-9):.0%}'
              + f'; distance mean cure {e["cure"][u].mean():.2f} on {e["on"][u].mean():.2f} mix {e["mix"][u].mean():.2f}')
    bk = use & (cov > .02); full = use & (cov > .6)
    for lab_, u in (('touched cells', bk), ('covered over .6', full), ('covered .02 to .3', use & (cov > .02) & (cov < .3)), ('left, clipped', use & clip & (cov == 0))):
        if u.sum(): print(f'  {lab_:<18} {u.sum():4d}: distance, middle: ' + ', '.join(f'{k} {np.median(e[k][u]):.1f}' for k in e) + ' | strength 4.5 to 6.2 and 3.3 to 4.5 px, together: ' + ', '.join(k + ' ' + ' '.join(f'{x:.2f}' for x in strength(P[k], SA, SB, u)[1][3:5]) for k in e))
    del E, D, P, SA, SB
