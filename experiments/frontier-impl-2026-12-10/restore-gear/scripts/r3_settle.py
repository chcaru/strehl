"""Lane restore-gear, round 3, part A: R3's settling experiment (restoration.md R3 step 1) on kept data.

  python r3_settle.py design <stack>          designs, controls, the design table      (results/round3/<stack>-design.txt)
  python r3_settle.py apply <stack>           readings 1 to 3 on the unrestored master   (results/round3/<stack>-readings.json)
  python r3_settle.py engine <restored> <unrestored> <fc>   readings 1 and 2 on two engine renders of one capture
  python r3_settle.py crops <stack> <y> <x>   reading 4: 400 px crops, today / g 0.72 / 0.77 / 0.86, and lifted

Stacks: `prod` (the product stack, f/8, focus 56 270; its physical cutoff DERIVED 0.41-0.43, 0.42 used; the lens
table of the print sweeps at closest focus scaled in frequency by 0.42 / 0.39) and `e1` (E1, f/8 at closest focus;
physical cutoff 0.39, the table as measured). Each from its own render's STREHL_OPTICAL_RESTORE_DUMP (green: the
merged halves' signal, their noise / 2) and log (the engine's cutoff, target, blend transfer, designed rise and its
kernel's signal gain by band), with the design code of the optics lane (`optics/target_e1.py`: `design`, `score`,
imported, not copied). Responses: today's (the engine's model and Gaussian target, re-made), and the aperture
family T = MTF_diff(f / fc)^g, g 0.72 / 0.77 / 0.86, on the true model (lens table x photosite x blend). The blend
transfer of the true model: the engine's for E1 (0.89 falling from 1 at zero, as the lane), 1.0 for the product
stack (round 2: the fold's own transfer is 1.02-1.04 on shallow tiles; the engine's 1.07 is the premise failing).

Each response is applied to the unrestored master's green as a plain radial filter: its 256 x 256 design turned into
a spatial kernel truncated at radius 32 (the engine's largest), convolved in linear values; no glint carry, no noise
gate. Readings:
 1. the leak: noise power on ground tiles (256 px, level under 8 % of the 99th percentile tile level), restored over
    unrestored, in 0.30 to the cutoff and the cutoff to 0.50 cycles/px; tiles without and with glints (any sample
    over 16 x the tile median).
 2. the ring: glint cores = green at least 16 x the local body level (32 px block medians, the largest of each
    block's 3 x 3 neighbourhood: the carry's body); the annulus 3 to 8 px outside them. The share of annulus samples
    darkened below half the unrestored, and the median change over the local body. Responses applied uncapped and
    with the glints capped at 4 x the body (the carry: the capped layer filtered, the excess added back).
 3. what is given up: power on textured in-focus tiles (top tenth of 0.15-0.35 power over level squared, the
    unrestored master) in 0.15-0.30 and 0.30-0.38 cycles/px, each response over today's.
"""
import importlib.util
import json
import pathlib
import re
import sys

import numpy as np
import tifffile
from scipy.ndimage import binary_dilation, maximum_filter, zoom
from scipy.signal import fftconvolve

HERE = pathlib.Path(__file__).resolve().parent
OPT = pathlib.Path('C:/dev/blog/death-of-software/projects/strehl/experiments/frontier-2026-12-10/optics')
_s = importlib.util.spec_from_file_location('te', OPT / 'target_e1.py')
te = importlib.util.module_from_spec(_s)
_s.loader.exec_module(te)
MODEL = json.loads((OPT / 'results' / 'r1-model.json').read_text())
SCR = pathlib.Path('C:/strehl-scratch/impl/restore-gear')
RES = HERE.parents[0] / 'results' / 'round3'
RES.mkdir(parents=True, exist_ok=True)
STACKS = {
    'prod': dict(dump='prod.json', default='r3-prod-def', off='r3-prod-off', fc=0.42, scale=0.42 / 0.39,
                 true_blend=1.0),
    'e1': dict(dump='e1.json', default='r3-e1-def', off='r3-e1-off', fc=0.39, scale=1.0, true_blend=None),
}
GS = (0.72, 0.77, 0.86)
N = te.N
FR = te.FR
R_MAX = 32


def log_values(tag):
    t = (SCR / 'out' / tag / 'log.txt').read_text(encoding='utf-8', errors='replace')
    g = re.search(r'G: cutoff ([0-9.]+) cycles/px.*?blend transfer at 0.2/0.3/0.4 ([0-9.]+)/([0-9.]+)/([0-9.]+)', t)
    sig = float(re.search(r'target Gaussian sigma ([0-9.]+) px', t).group(1))
    gs = re.search(r'G: noise power in 0.30-0.50 cycles/px x([0-9.]+) designed, x([0-9.]+) delivered; signal '
                   r'amplitude at 0.1-0.2/0.2-0.3/0.3-0.4/0.4-0.5 cycles/px x([0-9.]+)/x([0-9.]+)/x([0-9.]+)/x([0-9.]+)', t)
    return dict(fc=float(g.group(1)), blend=[float(g.group(i)) for i in (2, 3, 4)], sigma=sig,
                rise_designed=float(gs.group(1)), rise_delivered=float(gs.group(2)),
                kernel_gain=[float(gs.group(i)) for i in (3, 4, 5, 6)])


def designs(name):
    st = STACKS[name]
    D = json.loads((SCR / 'dumps' / st['dump']).read_text())
    L = log_values(st['default'])
    c = np.array(D['centres'])
    g = D['channels'][1]
    signal = np.array(g['out_signal'])
    noise2d = te.radial(c, np.array(g['out_noise']) / 2.0, FR)
    rc = np.array(MODEL['centres'])
    tq = [(0.0, 1.0)] + [(float(f) * st['scale'], float(v)) for f, v in zip(rc, MODEL['transfer']['f8'])
                         if v is not None and np.isfinite(v)] + [(st['fc'], 0.0)]
    tf, tv = np.array([t[0] for t in tq]), np.array([t[1] for t in tq])
    Q2 = np.interp(FR, tf, tv, right=0.0)
    Q1 = np.interp(c, tf, tv, right=0.0)
    eb = L['blend'][0]
    tb = st['true_blend'] if st['true_blend'] is not None else eb
    # The engine's blend transfer is flat from 0.02 (blend_transfer); the lane let the true model's fall from 1 at 0.
    Be2 = np.full_like(FR, eb)
    Be1 = np.full_like(c, eb)
    Bt2 = 1 - (1 - tb) * np.clip(FR / 0.06, 0, 1)
    Bt1 = 1 - (1 - tb) * np.clip(c / 0.06, 0, 1)
    He = te.mtf_diff(FR / L['fc']) * te.SINC2 * Be2
    Ht = Q2 * te.SINC2 * Bt2
    la_e, al_e = te.object_fit(c, signal, te.mtf_diff(c / L['fc']) * np.sinc(c) * Be1)
    la_t, al_t = te.object_fit(c, signal, Q1 * np.sinc(c) * Bt1)
    gauss = np.exp(-2 * np.pi ** 2 * L['sigma'] ** 2 * FR ** 2)
    out = {'today': te.design(He, L['fc'], la_e, al_e, noise2d, gauss)}
    for gg in GS:
        out['g %.2f' % gg] = te.design(Ht, st['fc'], la_t, al_t, noise2d, te.mtf_diff(FR / st['fc']) ** gg)
    model = dict(He=He, Ht=Ht, noise2d=noise2d, la_e=la_e, al_e=al_e, L=L, fc=st['fc'])
    return out, model


def kernel(G):
    """The response's spatial kernel, truncated at radius R_MAX, and the truncated kernel's response."""
    k = np.fft.fftshift(np.real(np.fft.ifft2(G)))
    c = N // 2
    k = k[c - R_MAX:c + R_MAX + 1, c - R_MAX:c + R_MAX + 1].astype(np.float32)
    pad = np.zeros((N, N))
    pad[c - R_MAX:c + R_MAX + 1, c - R_MAX:c + R_MAX + 1] = k
    resp = np.real(np.fft.fft2(np.fft.ifftshift(pad)))
    return k, resp


def band_gain(resp, w, lo, hi):
    m = (FR >= lo) & (FR < hi)
    return float(np.sqrt((resp[m] ** 2 * w[m]).sum() / w[m].sum()))


def cmd_design(name):
    G, md = designs(name)
    L = md['L']
    band = (FR >= 0.30) & (FR < 0.50)
    lines = ['stack %s: engine cutoff %.3f, target %.2f px, blend %.2f; physical cutoff %.3f' % (
        name, L['fc'], L['sigma'], L['blend'][0], md['fc'])]
    Gt = G['today']
    rise = float((Gt[band] ** 2 * md['noise2d'][band]).sum() / md['noise2d'][band].sum())
    lines.append('CONTROL today re-made: designed rise x%.2f against the log x%.2f' % (rise, L['rise_designed']))
    S = np.exp(md['la_e']) * np.maximum(FR, 1e-3) ** (-md['al_e']) * md['He'] ** 2
    _, resp = kernel(Gt)
    kg = [band_gain(resp, S, lo, lo + 0.1) for lo in (0.1, 0.2, 0.3, 0.4)]
    lines.append('CONTROL today truncated kernel, signal gain by band 0.1-0.2/0.2-0.3/0.3-0.4/0.4-0.5: %s against '
                 'the log %s' % ('/'.join('x%.2f' % v for v in kg), '/'.join('x%.2f' % v for v in L['kernel_gain'])))
    rng = np.random.default_rng(3)
    wn = rng.normal(0, 1, (1024, 1024)).astype(np.float32)
    Fw = np.abs(np.fft.fft2(wn)) ** 2
    f1 = np.fft.fftfreq(1024)
    FRw = np.hypot(f1[:, None], f1[None, :])
    bw = (FRw >= 0.30) & (FRw < 0.50)
    lines.append('%-10s %s' % ('response', 'MTF 0.1/0.2/0.3 (true system)  rise 0.30-0.50 design/white-noise plane  '
                                           'lobe %  fwhm'))
    for nm, Gr in [('identity', np.ones_like(FR))] + list(G.items()):
        k, resp = kernel(Gr)
        y = fftconvolve(wn, k, mode='same')
        Fy = np.abs(np.fft.fft2(y)) ** 2
        white = float(Fy[bw].sum() / Fw[bw].sum())
        white_design = float((resp[band] ** 2).mean())
        m, r, allp, over, lobe, fw = te.score(Gr, md['Ht'], md['noise2d'])
        lines.append('%-10s %.3f %.3f %.3f   x%.2f   white: design x%.2f plane x%.2f   %.2f   %.2f' % (
            nm, *m, r, white_design, white, lobe, fw))
    txt = '\n'.join(lines)
    (RES / ('%s-design.txt' % name)).write_text(txt + '\n')
    print(txt)


def green(tag):
    m = tifffile.memmap(str(SCR / 'out' / tag / 'master.tiff'))
    return np.ascontiguousarray(m[..., 1], dtype=np.float32)


def body_level(g):
    h, w = g.shape
    B = 32
    hb, wb = h // B, w // B
    med = np.median(g[:hb * B, :wb * B].reshape(hb, B, wb, B).transpose(0, 2, 1, 3).reshape(hb, wb, -1), axis=2)
    med = maximum_filter(med, 3)
    up = zoom(med, (h / hb, w / wb), order=1)
    return np.maximum(up[:h, :w], 1e-6).astype(np.float32)


def tiles(g):
    T = 256
    h, w = g.shape
    pts = [(y, x) for y in range(T, h - 2 * T, T) for x in range(T, w - 2 * T, T)]
    lv = np.array([g[y:y + T, x:x + T].mean() for y, x in pts])
    top = np.percentile(lv, 99)
    ground = [p for p, l in zip(pts, lv) if l <= 0.08 * top]
    f1 = np.fft.fftfreq(T)
    FRt = np.hypot(f1[:, None], f1[None, :])
    H = (np.hanning(T)[:, None] * np.hanning(T)[None, :]).astype(np.float32)
    ring = (FRt >= 0.15) & (FRt < 0.35)
    tex = []
    for (y, x), l in zip(pts, lv):
        if l <= 0.08 * top:
            continue
        t = g[y:y + T, x:x + T]
        tex.append((float((np.abs(np.fft.fft2((t - t.mean()) * H))[ring] ** 2).sum() / max(l, 1e-9) ** 2), (y, x)))
    tex.sort()
    textured = [p for _, p in tex[-max(1, len(tex) // 10):]]
    return ground, textured, FRt, H


def band_power(g, pts, FRt, H, bands):
    out = np.zeros((len(pts), len(bands)))
    for i, (y, x) in enumerate(pts):
        t = g[y:y + 256, x:x + 256]
        P = np.abs(np.fft.fft2((t - t.mean()) * H)) ** 2
        for j, (lo, hi) in enumerate(bands):
            out[i, j] = P[(FRt >= lo) & (FRt < hi)].sum()
    return out


def ring_reading(u, r, body):
    core = u >= 16 * body
    ann = binary_dilation(core, iterations=8) & ~binary_dilation(core, iterations=2)
    a_u, a_r, a_b = u[ann], r[ann], body[ann]
    return dict(cores=int(core.sum()), annulus=int(ann.sum()),
                darkened_half=float(np.mean(a_r < 0.5 * a_u)),
                median_change_over_body=float(np.median((a_r - a_u) / a_b)))


def glint_tiles(g, pts):
    out = []
    for y, x in pts:
        t = g[y:y + 256, x:x + 256]
        out.append(bool(t.max() > 16 * max(np.median(t), 1e-6)))
    return np.array(out, dtype=bool)


def leak(u, r, ground, FRt, H, fc):
    if not ground:
        return {'no glints': None, 'with glints': None}
    bands = [(0.30, fc), (fc, 0.50)]
    pu = band_power(u, ground, FRt, H, bands)
    pr = band_power(r, ground, FRt, H, bands)
    gl = glint_tiles(u, ground)
    d = {}
    for lab, m in (('no glints', ~gl), ('with glints', gl)):
        if m.sum() == 0:
            d[lab] = None
            continue
        d[lab] = dict(n=int(m.sum()), below_cutoff=float(np.median(pr[m, 0] / pu[m, 0])),
                      past_cutoff=float(np.median(pr[m, 1] / pu[m, 1])))
    return d


def cmd_apply(name):
    G, md = designs(name)
    st = STACKS[name]
    u = green(st['off'])
    body = body_level(u)
    ground, textured, FRt, H = tiles(u)
    res = {'ground_tiles': len(ground), 'textured_tiles': len(textured), 'fc': md['fc']}
    bands3 = [(0.15, 0.30), (0.30, 0.38)]
    p_today = None
    for nm, Gr in G.items():
        k, _ = kernel(Gr)
        r = fftconvolve(u, k, mode='same').astype(np.float32)
        cap = 4 * body
        capped = np.minimum(u, cap)
        rc = fftconvolve(capped, k, mode='same').astype(np.float32) + (u - capped)
        d = {'leak': leak(u, r, ground, FRt, H, md['fc']),
             'ring_uncapped': ring_reading(u, r, body), 'ring_capped4': ring_reading(u, rc, body)}
        p = band_power(rc, textured, FRt, H, bands3)
        if nm == 'today':
            p_today = p
        d['given_up_vs_today'] = [float(np.median(np.sqrt(p[:, j] / p_today[:, j]))) for j in range(2)]
        res[nm] = d
        print(nm, json.dumps(d))
    (RES / ('%s-readings.json' % name)).write_text(json.dumps(res, indent=1) + '\n')


def cmd_engine(restored, unrestored, fc):
    u = green(unrestored)
    r = green(restored)
    body = body_level(u)
    ground, _, FRt, H = tiles(u)
    d = {'leak': leak(u, r, ground, FRt, H, fc), 'ring': ring_reading(u, r, body)}
    print('%s over %s:' % (restored, unrestored), json.dumps(d))
    (RES / ('engine-%s.json' % restored)).write_text(json.dumps(d, indent=1) + '\n')


def cmd_crops(name, y, x):
    import importlib.util as iu
    GW = HERE.parents[1] / 'gate-windows' / 'scripts' / 'crops-gw.py'
    s2 = iu.spec_from_file_location('cg', GW)
    cg = iu.module_from_spec(s2)
    s2.loader.exec_module(cg)
    from PIL import Image
    G, md = designs(name)
    st = STACKS[name]
    m = tifffile.memmap(str(SCR / 'out' / st['off'] / 'master.tiff'))
    pad = R_MAX + 2
    px = 400
    win = np.asarray(m[y - pad:y + px + pad, x - pad:x + px + pad, :3], np.float32)
    white = float(np.percentile(np.asarray(m[::8, ::8, 1], np.float32), 99.5))
    names = ['today'] + ['g %.2f' % g for g in GS]
    panels = []
    for nm in names:
        k, _ = kernel(G[nm])
        out = np.stack([fftconvolve(win[..., c], k, mode='same') for c in range(3)], -1)[pad:pad + px, pad:pad + px]
        panels.append(out)
    for lift, suffix in ((1.0, ''), (8.0, '-lifted')):
        img = Image.new('RGB', (len(panels) * px + 8 * (len(panels) - 1), px), (0, 0, 0))
        for i, p in enumerate(panels):
            im = Image.fromarray((cg.srgb(p * lift / white) * 255 + 0.5).astype(np.uint8))
            cg.letter(im, 'ABCD'[i])
            img.paste(im, (i * (px + 8), 0))
        path = HERE.parents[0] / 'pictures' / ('r3-%s%s.png' % (name, suffix))
        img.save(path)
        meta = dict(origin_x=x, origin_y=y, px=px, white=white, lift=lift, panels=dict(zip('ABCD', names)),
                    master=st['off'], note='each panel: the response applied to the unrestored master, linear, '
                    'per channel, no carry, no gate')
        path.with_suffix('.json').write_text(json.dumps(meta, indent=1) + '\n')
        print(path, meta)


if __name__ == '__main__':
    cmd = sys.argv[1]
    if cmd == 'design':
        cmd_design(sys.argv[2])
    elif cmd == 'apply':
        cmd_apply(sys.argv[2])
    elif cmd == 'engine':
        cmd_engine(sys.argv[2], sys.argv[3], float(sys.argv[4]))
    elif cmd == 'crops':
        cmd_crops(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
