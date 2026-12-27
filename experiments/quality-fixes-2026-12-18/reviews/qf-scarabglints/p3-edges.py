"""Point 3: the edge of the mask. a. the author's seam check with a planted step and with half of it; b. a signed form of mine; c. dark rims that the edge cuts;
d. twenty edges to look at, ten chosen and ten by lot: written to out/edges.json."""
from rv import *
CAM = lambda v: v @ M.CAMERA * 14848
rng = np.random.default_rng(20261227); every, pool = {}, []
for name in NAMES:
    w, (x0, y0), on, cure = his(name); h, wd = w.shape; m = np.load(R / 'out' / f'mask-{name}.npy'); mix = M.mix(on, cure, m)
    print('##', name); c_on = CAM(on)
    for p in (0, .02, .04, .08, .125, .25):
        z = bench.seam(CAM(M.mix(on * (1 + p), cure, m)), m, c_on, glint=1e9); s, b = np.asarray(z.step), np.asarray(z.beside)
        z2 = bench.seam(CAM(M.mix(on * (1 + p), cure, m)), m, CAM(cure), glint=1e9); s2 = np.asarray(z2.step)
        print(f'  planted {p:5.1%}: his figure, the step without its sign, middle {np.median(np.abs(s)):.3f}, beside {np.median(np.abs(b)):.3f} | mine, with its sign, middle {np.median(s):+.3f} +- {1.25 * s.std() / len(s) ** .5:.3f} | against the cure {np.median(np.abs(s2)):.3f} signed {np.median(s2):+.3f}; pieces {len(s)}, with its usual limit {len(np.asarray(bench.seam(CAM(M.mix(on * (1 + p), cure, m)), m, c_on).step)) if p in (0, .25) else "-"}', flush=True)
    # c. dark rims of `on` that the cure has not: smooth light within 3 to 12 px of a glint of `on`, under .7 of the cure's; pieces of 25 px or more
    top = cv2.dilate(((on @ M.CAMERA).max(2) > M.CLIP).astype(np.uint8), M.disc(12)) > 0; lum = lambda v: blur(np.maximum(CAM(v)[..., 1], 0), 1.)
    a, b = lum(on), lum(cure); dark = top & (a < .7 * b) & (b > 60); n, lab, st, mid = cv2.connectedComponentsWithStats(dark.astype(np.uint8)); cutp, inn, out_ = [], 0, 0
    for k in range(1, n):
        if st[k, 4] < 25: continue
        q = m[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]][lab[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] == k]; share = float((q > .5).mean())
        inn += share > .9; out_ += share < .1
        if .1 <= share <= .9: cutp.append((round(share, 2), int(st[k, 4]), int(mid[k][0] + x0), int(mid[k][1] + y0)))
    cutp.sort(key=lambda v: -v[1] * min(v[0], 1 - v[0])); print(f'  places where `on` is under .7 of the cure beside a glint (rims, or a disc of the cure gone): whole inside {inn}, whole outside {out_}, cut by the edge {len(cutp)}: {cutp[:8]}')
    # and what it leaves behind: light of the cure's disc that stands outside the mask: cure over 1.4 times `on`, touching the mask
    ring = (cv2.dilate((m > .5).astype(np.uint8), M.disc(8)) > 0) & (m < .1) & (b > 1.4 * a) & (b > 60); n, lab, st, mid = cv2.connectedComponentsWithStats(ring.astype(np.uint8)); left = sorted(((int(st[k, 4]), int(mid[k][0] + x0), int(mid[k][1] + y0)) for k in range(1, n) if st[k, 4] >= 20), reverse=True)
    print(f'  light of the cure left just outside the mask, over 1.4 times `on`, pieces of 20 px or more: {len(left)}: {left[:8]}')
    d = blur(np.abs(root(on) - root(cure)).max(2), .7); e = (m > .3) & (m < .7); inside = np.zeros_like(e); inside[60:-60, 60:-60] = True; e &= inside
    print(f'  the two merges on the edge, in the root of the light: middle {np.median(d[e]):.3f}, 9 of 10 under {np.quantile(d[e], .9):.3f}, 99 of 100 under {np.quantile(d[e], .99):.3f}, most {d[e].max():.3f}')
    i, j = np.nonzero(e); every[name] = dict(cut=cutp[:3], left=left[:3], worst=[]); dd = np.where(e, d, 0)
    for _ in range(4):
        a_, b_ = np.unravel_index(dd.argmax(), dd.shape); every[name]['worst'].append((int(b_ + x0), int(a_ + y0))); dd[max(a_ - 60, 0):a_ + 60, max(b_ - 60, 0):b_ + 60] = 0
    pool += [(name, int(b_ + x0), int(a_ + y0)) for a_, b_ in zip(i, j)]
lot = []
for k in rng.permutation(len(pool)):
    p = pool[k]
    if all(p[0] != q[0] or max(abs(p[1] - q[1]), abs(p[2] - q[2])) > 60 for q in lot): lot.append(p)
    if len(lot) == 10: break
print('by lot:', lot); (R / 'out/edges.json').write_text(json.dumps({'named': every, 'lot': lot}))
