"""Train a bias-free network on a stack's own half-stack pair (Noise2Noise, Lehtinen et al. 2018).

  python train.py <name> --a A.tiff --b B.tiff [--ta TA.tiff --tb TB.tiff] [--kind cnn] [--iters 6000]
                  [--extra a2,b2[,ta2,tb2] ...] [--seed 1] [--all-blocks]

A, B: the two halves the network reads (the picture folded from the odd planes, from the even planes). The
target of A is TB and of B is TA (default: B and A themselves = denoise; pass the engine's restored halves
for "restore"). Both directions are trained. Crops come only from TRAIN blocks (lib.blocks) unless
--all-blocks (for a model that is applied to another stack).

Loss: mean over channels and over the pixels where the halves agree (1 - mismatch mask) of
((f(x, s) - y) / s_T)^2, s_T the target half's noise sd with its level taken from the INPUT. The weight is a
function of the input and of smooth block maps, so the minimiser
is still the conditional mean of the target given the input: of the clean picture for "denoise", of the
linearly restored clean picture for "restore" (the target's noise is zero-mean given the input half because
it comes from other frames). The mask removes the pixels where the halves are different PICTURES (glints, a
different plane elected); it is cut at 4 to 6 noise sd over nine pixels, so it does not select on the noise
and does not pull the minimiser toward the identity. No clean picture, no outside data.

Writes <scratch>/models/<name>.pt and <name>.json (loss curve; held-out loss on test blocks every 500
steps; identity loss for scale: 2.0 for a pure-noise pair in these units).
"""
import argparse
import json
import time

import numpy as np
import torch

import lib

torch.backends.cudnn.allow_tf32 = False
torch.backends.cuda.matmul.allow_tf32 = False
torch.backends.cudnn.benchmark = True


def prep(a_path, b_path, ta_path=None, tb_path=None):
    a, b = lib.to_t(lib.load(a_path)), lib.to_t(lib.load(b_path))
    d = lib.highpass_diff(a, b)
    k, r = lib.noise_model(a, b, d=d)
    g = lib.mismatch(a, b, lib.noise_map(a, b, d=d, r=r), d=d, grow=lib.GUARD)
    del d
    sa, sb = lib.smooth_sd(a, k, r), lib.smooth_sd(b, k, r)      # each from its own half only
    ra, rb = lib.rho_of(a, k, r, sa), lib.rho_of(b, k, r, sb)
    kr = None
    if ta_path:
        ta, tb = lib.to_t(lib.load(ta_path)), lib.to_t(lib.load(tb_path))
        d = lib.highpass_diff(ta, tb)
        kt, _ = lib.noise_model(ta, tb, d=d, r=r)
        g = torch.maximum(g, lib.mismatch(ta, tb, lib.noise_map(ta, tb, d=d, r=r), d=d, grow=lib.GUARD))
        kr = (k / kt).sqrt()                                     # input noise sd over target noise sd
        del d, kt
    else:
        ta, tb = a, b
    del k
    print('level floor r %.3g; guarded share %.2f %% of pixels' % (r, 100 * float((g > 0.5).float().mean())), flush=True)
    return dict(a=a, b=b, sa=sa, sb=sb, ra=ra, rb=rb, ta=ta, tb=tb, kr=kr, g=g[None])


def sample(sets, blocks_of, n, size, rng):
    """-> u (input in noise units and the reference channel), t (target correction in noise units),
    w (s~ / target sd, 3 channels, then the mismatch mask)."""
    us, ts, ws = [], [], []
    for _ in range(n):
        k = rng.integers(len(sets))
        d = sets[k]
        y0, x0 = blocks_of[k][rng.integers(len(blocks_of[k]))]
        yy = y0 + rng.integers(0, lib.BLOCK - size + 1)
        xx = x0 + rng.integers(0, lib.BLOCK - size + 1)
        H, W = d['a'].shape[1:]
        ap = lib.MEAN_BOX // 2                     # apron so that the local mean is the picture's, not the crop's
        yy = min(max(yy, ap), H - size - ap)
        xx = min(max(xx, ap), W - size - ap)
        big = (slice(None), slice(yy - ap, yy + size + ap), slice(xx - ap, xx + size + ap))
        sl = (slice(None), slice(yy, yy + size), slice(xx, xx + size))
        cut = (slice(None), slice(ap, ap + size), slice(ap, ap + size))
        if rng.random() < 0.5:
            xb, y, stb, rho = d['a'][big], d['tb'][sl], d['sa'][big], d['ra'][sl]
        else:
            xb, y, stb, rho = d['b'][big], d['ta'][sl], d['sb'][big], d['rb'][sl]
        ub = xb / stb
        x, st = xb[cut], stb[cut]
        # the loss weight is s~ over the target half's noise sd with its level taken from the INPUT
        # (1 / rho, times the input-to-target noise ratio for "restore"): a function of the input and of
        # smooth block maps only, never of the target's pixels
        wt = (1.0 / rho).expand(3, -1, -1) if d['kr'] is None else d['kr'][sl] / rho
        u, t, w = torch.cat([(ub - lib.box(ub, lib.MEAN_BOX))[cut], rho], 0), (y - x) / st, torch.cat([wt, d['g'][sl]], 0)
        q = rng.integers(8)
        if q & 1:
            u, t, w = u.flip(1), t.flip(1), w.flip(1)
        if q & 2:
            u, t, w = u.flip(2), t.flip(2), w.flip(2)
        if q & 4:
            u, t, w = u.transpose(1, 2), t.transpose(1, 2), w.transpose(1, 2)
        us.append(u)
        ts.append(t)
        ws.append(w)
    return torch.stack(us), torch.stack(ts), torch.stack(ws)


def loss_of(model, u, t, w, crop):
    """Mean of (1 - g) ((z - y) / s_T)^2 over the pixels where the halves agree: a pure-noise pair reads 2
    with no correction (x's noise + y's noise) and 1 with a perfect one (y's noise)."""
    c = model(u) if model is not None else 0.0
    e = ((c - t) * w[:, :3])[..., crop:-crop, crop:-crop]
    k = (1 - w[:, 3:])[..., crop:-crop, crop:-crop]
    return (k * e * e).sum() / (3 * k.sum()).clamp_min(1.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('name')
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--ta')
    ap.add_argument('--tb')
    ap.add_argument('--extra', action='append', default=[])
    ap.add_argument('--kind', default='cnn')
    ap.add_argument('--iters', type=int, default=6000)
    ap.add_argument('--batch', type=int, default=32)
    ap.add_argument('--size', type=int, default=128)
    ap.add_argument('--lr', type=float, default=1e-3)
    ap.add_argument('--seed', type=int, default=1)
    ap.add_argument('--all-blocks', action='store_true')
    ap.add_argument('--block', type=int)
    a = ap.parse_args()
    if a.block:
        lib.BLOCK = a.block
    torch.manual_seed(a.seed)
    rng = np.random.default_rng(a.seed)
    sets = [prep(a.a, a.b, a.ta, a.tb)]
    for e in a.extra:
        p = e.split(',')
        sets.append(prep(*p))
    tr_blocks, te_blocks = [], []
    for d in sets:
        tr, te = lib.blocks(d['a'].shape[1:])
        tr_blocks.append(tr + te if a.all_blocks else tr)
        te_blocks.append(te)
    model = lib.make(a.kind).to(lib.DEV)
    opt = torch.optim.Adam(model.parameters(), lr=a.lr)
    sched = torch.optim.lr_scheduler.OneCycleLR(opt, max_lr=a.lr, total_steps=a.iters, pct_start=0.05,
                                                final_div_factor=100.0)
    crop = 12
    curve, held = [], []
    vrng = np.random.default_rng(1234)
    vb = [sample(sets[:1], te_blocks[:1], 32, a.size, vrng) for _ in range(8)]   # fixed held-out crops of set 0
    with torch.no_grad():
        ident = float(np.mean([loss_of(None, *v, crop).item() for v in vb]))
    t0 = time.time()
    run = 0.0
    for it in range(1, a.iters + 1):
        loss = loss_of(model, *sample(sets, tr_blocks, a.batch, a.size, rng), crop)
        opt.zero_grad(set_to_none=True)
        loss.backward()
        torch.nn.utils.clip_grad_norm_(model.parameters(), 5.0)
        opt.step()
        sched.step()
        run = loss.item() if it == 1 else 0.98 * run + 0.02 * loss.item()
        if it % 500 == 0 or it == a.iters:
            model.eval()
            with torch.no_grad():
                hv = float(np.mean([loss_of(model, *v, crop).item() for v in vb]))
            model.train()
            curve.append((it, run))
            held.append((it, hv))
            print('%s it %5d train %.4f held-out %.4f (identity %.4f) %.0f s' % (a.name, it, run, hv, ident, time.time() - t0), flush=True)
    out = lib.SCRATCH / 'models'
    out.mkdir(parents=True, exist_ok=True)
    meta = {'name': a.name, 'a': a.a, 'b': a.b, 'ta': a.ta, 'tb': a.tb, 'extra': a.extra, 'kind': a.kind,
            'iters': a.iters, 'batch': a.batch, 'size': a.size, 'lr': a.lr, 'seed': a.seed, 'all_blocks': a.all_blocks,
            'params': sum(p.numel() for p in model.parameters()), 'seconds': time.time() - t0,
            'identity_loss': ident, 'train_curve': curve, 'heldout_curve': held}
    lib.save_model(out / (a.name + '.pt'), model, a.kind, meta)
    (out / (a.name + '.json')).write_text(json.dumps(meta, indent=1))
    print('saved', out / (a.name + '.pt'), 'params', meta['params'], '%.0f s' % meta['seconds'])


if __name__ == '__main__':
    main()
