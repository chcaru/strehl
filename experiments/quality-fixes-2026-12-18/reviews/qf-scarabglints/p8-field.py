"""The refused master, line 7: the cure and the new master over the whole animal, tile by tile. No mix is written. And what the mask would be there."""
from rv import *
import tifffile
NEW = next((HIS.parent / 'whole/green-scarab').glob('hand-*')) / 'master.tiff'; T = 128
P, C = (tifffile.memmap(f, mode='r') for f in (NEW, MASTER['cure'])); LINE = np.rot90(cv2.imread(str(TREE / 'finishes/green-scarab-a2/chosen/outline.png'), 0), -1); H, W = P.shape[:2]; assert LINE.shape == (H, W)
inside = np.zeros((H, W), bool)
for n in NAMES: w = inner(n); (x, y), (h, wd) = w.where(0, 0), w.shape; inside[x + 64:x + wd - 64, W - y - h + 64:W - y - 64] = True      # as the file lies
mask = np.zeros((H, W), np.uint8)
for a in range(0, H, 512):
    b, e = max(0, a - M.REACH), min(H, a + 512 + M.REACH); mask[a:a + 512] = np.ceil(M.rule(np.array(P[b:e]), np.array(C[b:e]))[a - b:a - b + min(512, H - a)] * 255)
np.save(R / 'out/mask-whole.npy', mask); near = cv2.distanceTransform((mask == 0).astype(np.uint8), 2, 5) <= 24
sh = np.fft.rfftfreq(T); rows = []
def shift(p, q):
    gy, gx = np.gradient((p + q) / 2); t = p - q; o = np.s_[12:-12, 12:-12]; gx, gy, t = gx[o], gy[o], t[o]; A = np.array([[(gx * gx).sum(), (gx * gy).sum()], [(gx * gy).sum(), (gy * gy).sum()]], float); return np.linalg.solve(A + 1e-9 * np.eye(2), [(gx * t).sum(), (gy * t).sum()])
for a in range(0, H - T + 1, T):
    p_, c_ = np.array(P[a:a + T]), np.array(C[a:a + T])
    for b in range(0, W - T + 1, T):
        s = np.s_[a:a + T, b:b + T]
        if (LINE[s] < 250).any(): continue
        p, c = p_[:, b:b + T], c_[:, b:b + T]; f = ~near[s] & (c.max(2) < .6); rp, rc = np.sqrt(np.clip(p, 0, None)), np.sqrt(np.clip(c, 0, None)); u = f.mean()
        if u < .3: continue
        d = np.abs(rp - rc).max(2)[f]; pg, cg = (np.minimum(v[..., 1], .77) for v in (rp, rc)); m = np.fft.irfft(np.fft.rfft(pg, axis=1) * np.exp(-2j * np.pi * sh * .1), n=T, axis=1).astype(np.float32); dr = float((blur(cg, .8) - blur(cg, 3.2)).std())
        rows.append((a + T // 2, b + T // 2, np.hypot(a + T / 2 - H / 2, b + T / 2 - W / 2), inside[s].all(), inside[s].any(), np.median(d), np.quantile(d, .9), dr, *shift(cg, pg), *shift(cg, m), np.median(c[f]), np.median((rp - rc)[f])))
r = np.array(rows, float); np.save(R / 'out/field.npy', r); in_, out_ = r[:, 3] == 1, r[:, 4] == 0; dr = r[:, 7] > np.median(r[:, 7]); mv = np.hypot(r[:, 8], r[:, 9]); print('tiles', len(r), 'inside', in_.sum(), 'outside', out_.sum(), 'with drawing', dr.sum())
print('shift px, tiles with drawing: middle, 99 %, most | inside', np.quantile(mv[in_ & dr], [.5, .99, 1]).round(4), '| outside', np.quantile(mv[out_ & dr], [.5, .99, 1]).round(4)); g = r[:, 10] - r[:, 8]; print('  moved by .1 px the same tiles read', np.quantile(g[dr], [.01, .5, .99]).round(4))
for lo, hi in ((0, 1200), (1200, 2400), (2400, 3600), (3600, 4800), (4800, 6000)):
    q = (r[:, 2] >= lo) & (r[:, 2] < hi); t = f'ring {lo} to {hi}: '
    for lab, z in (('inside', in_), ('outside', out_)):
        k = q & z; t += f'{lab} {k.sum()} tiles' + (f': part (root) middle {np.median(r[k, 5]):.5f}, at 9 of 10 px {np.median(r[k, 6]):.5f}, worst tile {r[k, 6].max():.4f}, over drawing {np.median(r[k, 6] / r[k, 7]):.4f}, light {np.median(r[k, 13] if 0 else r[k, 13]):+.6f}; shift ' + (f'{mv[k & dr].max():.4f}' if (k & dr).any() else '-') if k.any() else '') + ' | '
    print(t)
o = np.argsort(-np.where(out_ & dr, mv, 0))[:5]; print('farthest shifts, upright x,y:', [(int(r[k, 0]), int(W - 1 - r[k, 1]), round(mv[k], 3)) for k in o]); o = np.argsort(-np.where(out_, r[:, 6], 0))[:12]; print('tiles that part most:', [(int(r[k, 0]), int(W - 1 - r[k, 1]), round(r[k, 6], 3)) for k in o])
for k, q in (('the animal', LINE > 127), ('the windows', inside)): print('the mask, over a half, share of', k, f'{(mask[q] > 127).mean():.3%}, touched {(mask[q] > 0).mean():.3%}')
n, lab, st, mid = cv2.connectedComponentsWithStats((mask > 127).astype(np.uint8), None, None, None, 8); pk = []
for k in np.argsort(-st[1:, 4]) + 1: X, Y = int(mid[k][1]), int(W - 1 - mid[k][0]); pk.append((X, Y, int(st[k, 4]), bool(inside[X, int(mid[k][0])]), bool((LINE[st[k, 1]:st[k, 1] + st[k, 3], st[k, 0]:st[k, 0] + st[k, 2]] < 128).any())))
(R / 'out/pieces-whole.json').write_text(json.dumps(pk)); print(len(pk), 'pieces, outside the windows', sum(not v[3] for v in pk), '; over 2000 px', [v[:4] for v in pk if v[2] > 2000], '; at the outline', sum(v[4] for v in pk), [v[:3] for v in pk if v[4]][:8])
