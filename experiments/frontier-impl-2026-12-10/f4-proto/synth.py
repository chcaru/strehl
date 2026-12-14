"""Lane f4-proto, step 2: a control with a known truth, built from real planes.

  python synth.py [gap=12] [bg=n13-x4992-y5760] [hair gain=auto]

The hairs: a 200 px window of the moth's hair fringe over the black ground (crop c-fringe-x1450-y5000), every
plane as the camera recorded it: over black, each plane IS the hair's own through-focus picture, so the hairs'
blur needs no model. The background: a 200 px window of a single-layer textured crop of the same stack (default
the abdomen's scales), every plane as recorded. The stack is laid out so that the background's sharp plane sits
`gap` planes behind the hairs' (median) sharp plane, and composited with the occlusion model of census.md 4.1:

  I_k = H_k + (1 - M * D_r(k)) B_(k + shift),   r(k) = 0.742 px per plane x |k - k_h|   (census 4.2, bfly8)

M is the hairs' matte from their sharp planes (luma over the hairs' 95th percentile, clipped). The truth is
  T = H_sharp + (1 - M) B_sharp
(each layer at its own sharpest plane per pixel). The truth is right pixel by pixel only to the extent the
occlusion model and the matte are; the same model generates the planes, so it is a self-consistent truth.

Arms, each scored against T: STAND-IN (a seven-level Laplacian pyramid of the synthetic planes with soft-power
weights, energy^4 per level, not the engine: it is what "today" means here); RULE (proto.rule on the stand-in);
PLACEBO (proto.rule with the front plane read 8 planes too far back); BROKEN (the truth with every crossing
hair replaced by the plane where the layer behind is sharp: the defect planted at known places), with the
RULE and the PLACEBO run on it; and TRUTH itself through the counter
(an unbroken hair: must give 0 breaks), and TRUTH with a planted break (must be found).
Scores: rms error against T on the hairs (matte > 0.3), over the hairs and 1 blur radius around them (r at
the gap, in px), and far from them, in units of the truth's rms in the zone; the fine band's (0.8..2 px) rms
error on the hairs and in the zone in units of the truth's fine rms on the hairs; and the counter's breaks.
"""
import json
import pathlib
import sys

import numpy as np
from scipy import ndimage as ndi

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import f4lib as L  # noqa: E402
import hairs as Hh  # noqa: E402
import proto as Pr  # noqa: E402
import step1 as S1  # noqa: E402

gap = int(sys.argv[1]) if len(sys.argv) > 1 else 12
bgname = sys.argv[2] if len(sys.argv) > 2 else 'n13-x4992-y5760'
C_LAW = 0.742
S = 200


def disc(r):
    r = max(r, 0.0)
    R = int(np.ceil(r)) + 1
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]
    # area-sampled disc (4x supersampling)
    k = np.zeros_like(yy, np.float64)
    for oy in (-0.375, -0.125, 0.125, 0.375):
        for ox in (-0.375, -0.125, 0.125, 0.375):
            k += (np.hypot(yy + oy, xx + ox) <= max(r, 0.5))
    return k / k.sum()


def pyramid_fold(I, levels=7, p=4.0):
    """Stand-in fold: Laplacian pyramid per plane (Gaussian 1 px reduce/expand), per level soft-power weights
    from the local energy of the level's luma (energy^p, smoothed 1 px), base from the top level's weights."""
    n = len(I)

    def down(a):
        return np.stack([L.g2(a[..., c], 1.0)[::2, ::2] for c in range(3)], -1)

    def up(a, shape):
        z = np.zeros(shape + (3,), np.float32)
        z[::2, ::2] = a
        return np.stack([L.g2(z[..., c], 1.0) * 4 for c in range(3)], -1)
    pyrs = []
    for k in range(n):
        g = [I[k]]
        for _ in range(levels):
            g.append(down(g[-1]))
        lap = [g[i] - up(g[i + 1], g[i].shape[:2]) for i in range(levels)] + [g[-1]]
        pyrs.append(lap)
    out = []
    for lv in range(levels + 1):
        stack = np.stack([pyrs[k][lv] for k in range(n)])
        src = lv if lv < levels else levels - 1
        e = np.stack([L.g2((pyrs[k][src] @ L.LUMA) ** 2, 1.0) for k in range(n)])
        if lv == levels:
            e = np.stack([ndi.zoom(x, 0.5, order=1)[:stack.shape[1], :stack.shape[2]] for x in e]) if e.shape[1] != stack.shape[1] else e
        w = (e + 1e-12) ** p
        w /= w.sum(0, keepdims=True)
        out.append((stack * w[..., None]).sum(0))
    img = out[-1]
    for lv in range(levels - 1, -1, -1):
        img = up(img, out[lv].shape[:2]) + out[lv]
    return img.astype(np.float32)


def best_window(mask, score, size=S):
    best, at = -1, (0, 0)
    H, W = mask.shape
    for y in range(0, H - size + 1, 20):
        for x in range(0, W - size + 1, 20):
            v = score(y, x)
            if v > best:
                best, at = v, (y, x)
    return at


hd = L.load('bfly8', 'c-fringe-x1450-y5000')
ha = Hh.analyse(hd)
hy, hx = best_window(ha['hair'], lambda y, x: ha['hair'][y:y + S, x:x + S].sum() * (hd['mlum'][y:y + S, x:x + S] < 0.01).mean())
hw = (slice(hy, hy + S), slice(hx, hx + S))
H = hd['P'][:, hw[0], hw[1]]
hk = ha['kr'][hw][ha['hair'][hw]]
HAIR_GAIN = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
k_h = int(np.median(hk))
bd = L.load('bfly8', bgname)
btl = L.two_layer(bd['lum'])
kb_all = btl['k1']
by, bx = best_window(kb_all, lambda y, x: bd['mlum'][y:y + S, x:x + S].std() / (1 + np.std(kb_all[y:y + S, x:x + S])))
bw = (slice(by, by + S), slice(bx, bx + S))
k_bs = int(np.median(kb_all[bw]))
n = len(H)
k_b = k_h - gap
shift = k_bs - k_b
Bsrc = bd['P'][:, bw[0], bw[1]]
B = np.stack([Bsrc[int(np.clip(k + shift, 0, len(Bsrc) - 1))] for k in range(n)])
# the fringe's hairs are dim beside a lit background; scale the hair layer (light only: a brighter hair) so its
# 95th percentile is 1.5 x the background's median luma, unless a gain is given
h95 = np.percentile(L.gather(H, ha['kr'][hw])[ha['hair'][hw]] @ L.LUMA, 95)
if HAIR_GAIN <= 0:
    HAIR_GAIN = 1.5 * float(np.median(B[k_h - gap] @ L.LUMA)) / h95 if 0 <= k_h - gap < n else 1.0
H = H * HAIR_GAIN
# matte from the hairs' sharpest planes
Hs = L.gather(H, ha['kr'][hw])
hl = Hs @ L.LUMA
lev = np.percentile(hl[ha['hair'][hw]], 95)
M = np.clip(hl / lev, 0, 1).astype(np.float32)
I = np.empty_like(H)
for k in range(n):
    r = C_LAW * abs(k - k_h)
    MD = ndi.convolve(M, disc(r), mode='nearest') if r >= 0.5 else M
    I[k] = H[k] + (1 - MD)[..., None] * B[k]
Bs = L.gather(B, np.clip(kb_all[bw] - shift, 0, n - 1))
T = Hs + (1 - M)[..., None] * Bs
print('hair window crop (%d, %d), k_h %d (planes %d..%d over hair px 10..90 %%); background %s window (%d, %d), '
      'sharp plane %d, placed at %d (gap %d, shift %d); hair gain %.2f' % (
          hx, hy, k_h + 1, np.percentile(hk, 10) + 1, np.percentile(hk, 90) + 1, bgname, bx, by, k_bs + 1, k_b + 1,
          gap, shift, HAIR_GAIN), flush=True)
fold = pyramid_fold(I)
syn = {'P': I, 'lum': (I @ L.LUMA).astype(np.float32), 'master': fold, 'mlum': (fold @ L.LUMA).astype(np.float32),
       'planes': np.arange(1, n + 1)}
a = Hh.analyse(syn)
sk = Hh.skeleton(a['hair'])
rule = Pr.rule(syn, a, sk)
plac = Pr.rule(syn, a, sk, wrong=-8)
# BROKEN: the truth with every crossing hair (its pixels within 2 px of crossing skeleton pixels) replaced by
# the plane where the layer behind is sharp: a fold that follows the back on every crossing. The rule on it
# must come back toward the truth; the placebo must not.
Xs = sk & a['crosses']
breg = ndi.binary_dilation(Xs, np.ones((5, 5), bool)) & (M > 0.05)
broken = T.copy()
bplane = L.gather(I, a['jb'])
broken[breg] = bplane[breg]
synb = dict(syn, master=broken, mlum=(broken @ L.LUMA).astype(np.float32))
rule_b = Pr.rule(synb, a, sk)
plac_b = Pr.rule(synb, a, sk, wrong=-8)
hairzone = ndi.binary_dilation(M > 0.1, iterations=int(np.ceil(C_LAW * gap)))
far = ~ndi.binary_dilation(hairzone, iterations=4)
ref = np.sqrt(((T - T[hairzone].mean(0)) ** 2)[hairzone].mean())
res = {}
s_today = Hh.breaks(a, sk)['s_ref']
for nm, img in (('stand-in', fold), ('rule', rule['C']), ('placebo-8', plac['C']), ('truth', T),
                ('broken', broken), ('rule-on-broken', rule_b['C']), ('placebo-on-broken', plac_b['C'])):
    e = img - T
    c = S1.recount(a, sk, img, s_today)
    hp = M > 0.3
    fe = np.stack([L.band(img[..., j]) - L.band(T[..., j]) for j in range(3)], -1)
    fref = np.sqrt(np.mean(np.stack([L.band(T[..., j]) for j in range(3)], -1)[hp] ** 2))
    res[nm] = {'rms_hair': float(np.sqrt((e[hp] ** 2).mean()) / ref),
               'fine_rms_hair': float(np.sqrt((fe[hp] ** 2).mean()) / fref),
               'fine_rms_zone': float(np.sqrt((fe[hairzone] ** 2).mean()) / fref),
               'rms_hairzone': float(np.sqrt((e[hairzone] ** 2).mean()) / ref),
               'rms_far': float(np.sqrt((e[far] ** 2).mean()) / ref),
               'breaks': c['breaks'], 'lost_px': c['lost_px'], 'crossing_px': c['crossing_px']}
    print('%-10s rms on hairs %.3f, hair zone %.3f, far %.3f (truth rms units) | fine band rms on hairs %.3f, zone %.3f '
          '(truth fine rms on hairs) | breaks %d, lost px %d of %d crossing' % (
              nm, res[nm]['rms_hair'], res[nm]['rms_hairzone'], res[nm]['rms_far'], res[nm]['fine_rms_hair'],
              res[nm]['fine_rms_zone'], c['breaks'], c['lost_px'], c['crossing_px']), flush=True)
# planted break in the truth must be found
X = sk & a['crosses']
st = np.ones((3, 3), bool)
xl, nx = ndi.label(ndi.binary_dilation(X, st) & ndi.binary_dilation(sk, st), st)
yy, xx = np.mgrid[:S, :S]
found = planted = 0
backp = L.gather(I, a['jb'])
for i in range(1, nx + 1):
    m = (xl == i) & X
    if m.sum() < 5 or planted >= 8:
        continue
    ys, xs = np.nonzero(m)
    k = len(ys) // 2
    near = m & (np.hypot(xx - xs[k], yy - ys[k]) <= 8)
    reg = ndi.binary_dilation(near, np.ones((5, 5), bool))
    T2 = T.copy()
    T2[reg] = backp[reg]
    c2 = S1.recount(a, sk, T2, s_today)
    planted += 1
    found += int((c2['lost'] & ndi.binary_dilation(near, np.ones((3, 3), bool))).sum() >= 5)
res['truth_planted_break'] = [found, planted]
res['setup'] = {'gap': gap, 'hair_gain': float(HAIR_GAIN), 'fold_power': 4.0, 'k_h': k_h + 1, 'k_b': k_b + 1, 'background': bgname, 'hair_window': [hx, hy],
                'bg_window': [bx, by], 'hairzone_px': int(hairzone.sum()), 'far_px': int(far.sum())}
print('truth with a planted break: found %d / %d' % (found, planted))
od = L.ROOT / 'synth'
od.mkdir(parents=True, exist_ok=True)
(od / ('synth-gap%d-%s.json' % (gap, bgname.split('-')[0]))).write_text(json.dumps(res, indent=1) + '\n')
np.savez(od / ('synth-gap%d-%s.npz' % (gap, bgname.split('-')[0])), T=T, fold=fold, rule=rule['C'], placebo=plac['C'],
         broken=broken, rule_b=rule_b['C'], plac_b=plac_b['C'],
         M=M, I_front=I[k_h], I_back=I[k_b], ruleM=rule['M'], ruleW=rule['W'])
