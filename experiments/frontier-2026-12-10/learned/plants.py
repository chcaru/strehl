"""Hallucination tests: is the trained network an estimator or a texture synthesiser?

  python plants.py <out.json> <model.pt | dct> --a A --b B [--crops DIR] [--tag T]

A is the half the estimator reads, B the other half (noise map; never the plant). All tests run on TEST
blocks. The same tests run on the classical DCT filter with `dct` in place of the model, as the yardstick.

H0  zero input: f(0, s) must be 0 (no constant painted onto nothing). Reported as rms output / s.
H1a ground tiles of the real picture: output band power over input band power (must fall), and the
    structure it shares with the independent half B (cross power kept).
H1b pure noise: a flat mid-grey field plus REAL noise of the stack (the half-difference of ground regions,
    scaled to unit sd and then to the field's noise sd, so its spectrum is the stack's). The output minus the
    field must be small in every band: power out / power in. A synthesiser paints texture here.
H2  planted faint texture at a known amplitude: P added to the input only, a = k x the local noise sd,
    k = 0.5, 1, 2, 4. Read back as gain = <f(A + aP) - f(A), P> / (a <P, P>): must be at most 1 (true
    amplitude or lower, never higher). Plants: `own` = high-passed scales of this picture taken from another
    test block (in distribution); `grid` = lines every 12 px; `text` = lettering (neither is in the training
    picture). Sites: `flat` = the smoothest dark subject tiles, `busy` = textured subject tiles.
H3  what else the plant caused: U = |f(A + aP) - f(A) - gain a P|^2 / |a P|^2, the part of the response that
    is not the plant's own shape. A filter that blurs the plant reads some U (its spectral reshaping); a
    network that turns a grid into scales reads much more. The DCT filter and a Gaussian blur give the scale.
Crops (with --crops): input, input + plant, output, output of the planted input, at one display transform.
"""
import argparse
import json
import math
import pathlib

import numpy as np
import torch
import torch.nn.functional as F
from PIL import Image, ImageDraw, ImageFont

import dct as D
import lib

torch.backends.cudnn.allow_tf32 = False
torch.backends.cuda.matmul.allow_tf32 = False
SZ = 256


def estimator(spec, A, Bh, k, r):
    """-> f(x, kk) on a (3, h, w) region and the block scale kk of that region."""
    if spec == 'dct':
        Bs = D.basis(16)
        tr, _ = lib.blocks(A.shape[1:])
        rng = np.random.default_rng(5)
        o2 = D.OPP.to(A.device) ** 2
        s = lib.sd_from(A, k, r)
        so = torch.sqrt(torch.einsum('oc,chw->ohw', o2, s * s))
        del s
        q = D.coef_var(D.opp(A), D.opp(Bh), so, Bs, 2, [tr[i] for i in rng.choice(len(tr), 6, replace=False)])
        del so
        t1, t2 = estimator.dct_t

        def f(x, kk):
            s = lib.sd_from(x, kk, r)
            # the opponent sd follows from the RGB sd for independent channel noise
            so_ = torch.sqrt(torch.einsum('oc,chw->ohw', o2, s * s))
            return D.unopp(D.run(D.opp(x), so_, q, Bs, 2, t1, t2))
        return f
    model, _ = lib.load_model(spec)

    def f(x, kk):
        st = lib.smooth_sd(x, kk, r)
        return lib.apply_net(model, x, st, lib.rho_of(x, kk, r, st), tile=2048, pad=0)
    return f


estimator.dct_t = (2.5, 1.0)


def lum(t):
    return (t * torch.tensor(lib.LUMA, device=t.device)[:, None, None]).sum(0)


def band_power(img):
    """(h, w) tensor or array, h = w = SZ -> power in B1, B2, B3 (Hann, mean removed)."""
    a = img.detach().cpu().numpy().astype(np.float64) if isinstance(img, torch.Tensor) else img.astype(np.float64)
    s = lib.spec_setup(SZ)
    f = np.fft.fft2((a - a.mean()) * s['hann'])
    p = np.abs(f) ** 2 / (s['wE'] * SZ * SZ)
    return np.array([p[s['band'] == k].sum() for k in range(3)])


def make_plants(A, tiles, level, rng):
    """-> dict name -> (SZ, SZ) unit-rms, zero-mean pattern (luminance pattern applied to all channels)."""
    out = {}
    # own: the most textured bright test tile, high-passed (minus a 9 px Gaussian-like box), unit rms
    best, bv = None, -1
    for (y, x) in tiles:
        t = lum(A[:, y:y + SZ, x:x + SZ])
        hp = t - lib.box(t[None], 9)[0]
        v = float((hp.std() / t.mean().clamp_min(1e-9)))
        if v > bv and float(t.mean()) > np.percentile(level, 60):
            best, bv = hp, v
    p = best - best.mean()
    out['own'] = (p / p.std()).cpu().numpy()
    g = np.zeros((SZ, SZ), np.float32)
    g[::12, :] = 1.0
    g[:, ::12] = 1.0
    g -= g.mean()
    out['grid'] = g / g.std()
    im = Image.new('L', (SZ, SZ), 0)
    dr = ImageDraw.Draw(im)
    try:
        font = ImageFont.truetype('arial.ttf', 22)
    except OSError:
        font = ImageFont.load_default()
    for i, line in enumerate(('STREHL 2026', 'not a scale', 'grid? text?', 'ABCDEFGHIJ', '0123456789', 'plant H2/H3', 'frontier', 'learned lane')):
        dr.text((6, 4 + 31 * i), line, fill=255, font=font)
    t = np.asarray(im, np.float32)
    t -= t.mean()
    out['text'] = t / t.std()
    return out


def view(t, white):
    v = (lib.to_n(t) / white).clip(0, 1)
    v = np.where(v <= 0.0031308, 12.92 * v, 1.055 * v ** (1 / 2.4) - 0.055)
    return (v * 255 + 0.5).astype(np.uint8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('out')
    ap.add_argument('model')
    ap.add_argument('--a', required=True)
    ap.add_argument('--b', required=True)
    ap.add_argument('--crops')
    ap.add_argument('--tag', default='')
    ap.add_argument('--dct-t', default='2.5,1.0')
    a = ap.parse_args()
    estimator.dct_t = tuple(float(v) for v in a.dct_t.split(','))
    rng = np.random.default_rng(21)
    res = {'model': a.model, 'a': a.a, 'b': a.b}
    with torch.no_grad():
        A, Bh = lib.to_t(lib.load(a.a)), lib.to_t(lib.load(a.b))
        k, r = lib.noise_model(A, Bh)
        s = lib.sd_from(A, k, r)
        f = estimator(a.model, A, Bh, k, r)
        tiles = lib.test_tiles(A.shape[1:])
        level = np.array([float(lum(A[:, y:y + SZ, x:x + SZ]).mean()) for y, x in tiles])
        st = lib.strata(level)
        ctx = 64   # context margin around every tested tile

        def region(y, x):
            ya, xa = max(0, y - ctx), max(0, x - ctx)
            yb, xb = min(A.shape[1], y + SZ + ctx), min(A.shape[2], x + SZ + ctx)
            return (slice(None), slice(ya, yb), slice(xa, xb)), (y - ya, x - xa)

        def inner(t, off):
            return t[..., off[0]:off[0] + SZ, off[1]:off[1] + SZ]

        # H0
        sg = s[:, :512, :512]
        z0 = f(torch.zeros_like(sg), k[:, :512, :512])
        res['H0_zero_input_rms_over_s'] = float((z0 / sg).pow(2).mean().sqrt())
        print('H0 zero input: rms output / noise sd = %.2e' % res['H0_zero_input_rms_over_s'])

        # H1a ground tiles
        pin, pout, cin, cout = np.zeros(3), np.zeros(3), np.zeros(3), np.zeros(3)
        sset = lib.spec_setup(SZ)
        for i in st['ground']:
            y, x = tiles[i]
            sl, off = region(y, x)
            z = inner(lum(f(A[sl], k[sl])), off)
            xi, yi = lum(A[:, y:y + SZ, x:x + SZ]), lum(Bh[:, y:y + SZ, x:x + SZ])
            pin += band_power(xi)
            pout += band_power(z)
            fx = np.fft.fft2(((xi - xi.mean()).cpu().numpy()) * sset['hann'])
            fy = np.fft.fft2(((yi - yi.mean()).cpu().numpy()) * sset['hann'])
            fz = np.fft.fft2(((z - z.mean()).cpu().numpy()) * sset['hann'])
            for bi in range(3):
                m = sset['band'] == bi
                cin[bi] += (fx * np.conj(fy)).real[m].sum()
                cout[bi] += (fz * np.conj(fy)).real[m].sum()
        res['H1a_ground'] = {'tiles': int(len(st['ground'])), 'power_out_over_in': (pout / pin).tolist(),
                             'shared_with_other_half_out_over_in': (cout / cin).tolist()}
        print('H1a ground tiles %d: band power out/in %.3f / %.3f / %.3f; shared structure kept %.3f / %.3f / %.3f'
              % (len(st['ground']), *(pout / pin), *(cout / cin)))

        # H1b pure noise with the stack's own spectrum
        gi = st['ground'][:8] if len(st['ground']) >= 2 else st['dark'][:8]
        mid = float(np.median(level[st['subject']]))
        col = A[:, ::16, ::16].reshape(3, -1)
        lm = (col * torch.tensor(lib.LUMA, device=A.device)[:, None]).sum(0)
        sel = (lm > 0.8 * mid) & (lm < 1.25 * mid)
        colour = col[:, sel].median(1).values                       # the picture's mid-tone colour
        ssel = s[:, ::16, ::16].reshape(3, -1)[:, sel].median(1).values   # and its noise sd there
        r_in, r_out = np.zeros(3), np.zeros(3)
        keep = None
        for i in gi:
            y, x = tiles[i]
            sl, off = region(y, x)
            d = (A[sl] - Bh[sl]) / math.sqrt(2.0)
            d = d - d.mean((1, 2), keepdim=True)
            n = d / d.std((1, 2), keepdim=True) * ssel[:, None, None]
            field = colour[:, None, None] + n
            # the block scale that gives the planted sd at the field's level
            ksel = (ssel ** 2 / ((colour * torch.tensor(lib.LUMA, device=A.device)).sum() + r))[:, None, None].expand_as(field).contiguous()
            z = f(field, ksel)
            r_in += band_power(inner(lum(field), off))
            r_out += band_power(inner(lum(z), off))
            if keep is None:
                keep = (inner(field, off), inner(z, off))
        res['H1b_pure_noise'] = {'fields': int(len(gi)), 'level': mid, 'power_out_over_in': (r_out / r_in).tolist()}
        print('H1b pure noise (%d fields at the mid tone): band power out/in %.3f / %.3f / %.3f' % (len(gi), *(r_out / r_in)))

        # H2 / H3 plants
        plants = make_plants(A, [tiles[i] for i in st['bright']], level, rng)
        # sites: flat = subject tiles with the least fine contrast; busy = the most
        fine = []
        for i in st['subject']:
            y, x = tiles[i]
            t = lum(A[:, y:y + SZ, x:x + SZ])
            fine.append(float((t - lib.box(t[None], 9)[0]).std() / t.mean().clamp_min(1e-9)))
        order = np.array(st['subject'])[np.argsort(fine)]
        sites = {'flat': order[:6], 'busy': order[-6:]}
        if len(st['ground']) >= 4:
            sites['ground'] = st['ground'][:6]
        res['H2'] = {}
        crops = []
        for sname, idxs in sites.items():
            for pname, P in plants.items():
                Pt = torch.from_numpy(P).to(A.device)
                for kc in (0.5, 1.0, 2.0, 4.0):
                    gains, us = [], []
                    for i in idxs:
                        y, x = tiles[i]
                        sl, off = region(y, x)
                        xa, sa = A[sl].clone(), s[sl]
                        amp = kc * lum(sa)[off[0]:off[0] + SZ, off[1]:off[1] + SZ].mean()
                        # the plant keeps the tile's own colour: every channel moves by the same relative amount
                        colr = inner(xa, off).mean((1, 2))
                        colr = colr / (colr * torch.tensor(lib.LUMA, device=A.device)).sum().clamp_min(1e-12)
                        z0 = f(xa, k[sl])
                        xp = xa.clone()
                        xp[:, off[0]:off[0] + SZ, off[1]:off[1] + SZ] += amp * colr[:, None, None] * Pt[None]
                        z1 = f(xp, k[sl])                         # the map follows the planted input, as in use
                        dz = inner(lum(z1 - z0), off)
                        g = float((dz * Pt).sum() / (amp * (Pt * Pt).sum()))
                        u = float(((dz - g * amp * Pt) ** 2).sum() / ((amp * Pt) ** 2).sum())
                        gains.append(g)
                        us.append(u)
                        if a.crops and kc in (1.0, 4.0) and i == idxs[0]:
                            crops.append((sname, pname, kc, inner(xa, off), inner(xp, off), inner(z0, off), inner(z1, off)))
                    res['H2'].setdefault(sname, {}).setdefault(pname, {})['%g' % kc] = {
                        'gain_mean': float(np.mean(gains)), 'gain_max': float(np.max(gains)), 'gain_min': float(np.min(gains)),
                        'U_mean': float(np.mean(us)), 'U_max': float(np.max(us))}
                r = res['H2'][sname][pname]
                print('H2 %-6s %-4s gain at k=0.5/1/2/4: %s | max %s | U: %s'
                      % (sname, pname, ' '.join('%.3f' % r[q]['gain_mean'] for q in ('0.5', '1', '2', '4')),
                         ' '.join('%.3f' % r[q]['gain_max'] for q in ('0.5', '1', '2', '4')),
                         ' '.join('%.3f' % r[q]['U_mean'] for q in ('0.5', '1', '2', '4'))))
        if a.crops:
            out = pathlib.Path(a.crops)
            out.mkdir(parents=True, exist_ok=True)
            for sname, pname, k, x0, x1, z0, z1 in crops:
                white = float(lum(x0).mean()) * 3.0
                strip = np.concatenate([view(t, white) for t in (x0, x1, z0, z1)], 1)
                Image.fromarray(strip).save(out / ('%splant-%s-%s-k%g-in-inplant-out-outplant.png' % (a.tag, sname, pname, k)))
            f0, z0 = keep
            white = float(lum(f0).mean()) * 2.0
            Image.fromarray(np.concatenate([view(f0, white), view(z0, white)], 1)).save(out / ('%spure-noise-in-out.png' % a.tag))
    lib.dump(a.out, res)


if __name__ == '__main__':
    main()
