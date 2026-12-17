"""Lane c4-pair: the finished pictures (the product's SDR export with the owner's weevil look) and what is measured on
them: Web-size transfer and noise, clipped area, glint cores and their colour.

    python -I dev.py prep                       G1's display placement and the look fitted on G1 (once)
    python -I dev.py export <tag> [own]         <tag>-full.tiff and <tag>-web.tiff in dev/ (own: the master's own
                                                placement, as the product makes it; default: G1's, one transform)
    python -I dev.py web <set> <A> <B> <C>      Web-size gain through the probe, noise, at the owner's Web size
    python -I dev.py highlights <tag> [...]     clipped area and glint cores, on the masters and the full exports

Tool: crates/strehl-edit/examples/step-pair-develop.rs (lane step-pair's, with a `baseline` mode added by this lane),
release build of this worktree. The look: lane step-pair's look-fitted-on-F1.json (the owner's weevil look with its
heals and scale bar dropped; its global controls and dark key are the owner's), fitted again on G1's master with
its own spatial parameters (`fit`), then used unchanged for every arm. Full size and the owner's Web preset (long edge
2546 px, Mitchell, sharpening 0.5 / 0.8 px / 0.016). Display placement: G1's for every arm unless `own`.
"""
import json
import os
import pathlib
import subprocess
import sys

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import c4an  # noqa: E402  (sets the an.py paths)
import numpy as np  # noqa: E402
import tifffile  # noqa: E402

import an  # noqa: E402

SCR = c4an.SCR
DEV = SCR / 'dev'
TOOL = pathlib.Path('C:/strehl-scratch/impl/wt/c4-pair/target/release/examples/step-pair-develop.exe')
LOOK_IN = HERE.parent.parent / 'step-pair' / 'results' / 'look-fitted-on-F1.json'
RES = HERE.parent / 'results'


def run(args):
    r = subprocess.run([str(TOOL)] + [str(a) for a in args], capture_output=True, text=True)
    print(r.stdout.strip(), r.stderr.strip()[-2000:], 'exit', r.returncode, flush=True)
    assert r.returncode == 0
    return r.stdout


def prep():
    DEV.mkdir(parents=True, exist_ok=True)
    b = run(['baseline', c4an.RENDER / 'rigG1' / 'master.tiff']).strip().splitlines()[-1]
    (DEV / 'baseline-G1.json').write_text(b + '\n')
    run(['fit', LOOK_IN, c4an.RENDER / 'rigG1' / 'master.tiff', DEV / 'look-G1.json'])
    RES.mkdir(parents=True, exist_ok=True)
    (RES / 'baseline-G1.json').write_text(b + '\n')
    (RES / 'look-fitted-on-G1.json').write_text((DEV / 'look-G1.json').read_text())


def export(tag, own=False):
    args = ['export', DEV / 'look-G1.json', DEV, tag + ('-own' if own else ''), c4an.RENDER / tag / 'master.tiff']
    if not own:
        args.append((DEV / 'baseline-G1.json').read_text().strip())
    out = run(args)
    with open(DEV / 'exports.log', 'a', encoding='utf-8') as f:
        f.write(out)


def load_web(tag):
    m = tifffile.memmap(str(DEV / ('%s-web.tiff' % tag)))
    return np.asarray(m[..., 1], dtype=np.float32) / 65535.0


def web(setname, A, B, C):
    """Web tiles: 64 px on a 32 px Web grid whose footprint is at least half on detail tiles (non-glint) of the
    selection; flat Web tiles: at least half on flat-mid or flat-bright tiles. Gains through the probe as c4an
    (g(B:A|C), the null g(C:A|B), g(B:C|A)); noise: B3 and B4 power of the flat Web tiles."""
    sel = c4an.load_sel()
    imgs = {t: load_web(t) for t in (A, B, C)}
    H, W = imgs[A].shape
    k = W / 9504.0

    def cells(mask):
        cell = np.zeros((6336 // an.G + 2, 9504 // an.G + 2), np.float32)
        cell[(sel['ys'][mask] + 32) // an.G, (sel['xs'][mask] + 32) // an.G] = 1
        return cell
    cd = cells(sel['c_detail'])
    cf = cells(sel['c_flat_mid'] | sel['c_flat_bright'])
    ys, xs = np.meshgrid(np.arange(16, H - an.S - 16 + 1, an.G), np.arange(16, W - an.S - 16 + 1, an.G), indexing='ij')
    ys, xs = ys.ravel(), xs.ravel()

    def frac(cell):
        out = []
        for y, x in zip(ys, xs):
            c = cell[int(y / k) // an.G:int((y + an.S) / k) // an.G, int(x / k) // an.G:int((x + an.S) / k) // an.G]
            out.append(c.mean() if c.size else 0.0)
        return np.array(out)
    det = frac(cd) >= 0.5
    flat = frac(cf) >= 0.5
    use = det | flat
    ys, xs = ys[use], xs[use]
    det, flat = det[use], flat[use]
    C_ = {}
    for Z in (A, B, C):
        FZ = an.spectra(imgs[Z], ys, xs)
        for X in (A, B, C):
            if X == Z:
                continue
            gm = an.geom(imgs[Z], imgs[X], (0, H, 0, W))
            field = an.local_field(imgs[Z], imgs[X], gm, ys, xs, det)
            FX = an.cut(imgs[X], gm, ys, xs, field[:2])
            ry, rx = an.refine(FZ, FX)
            FX *= np.exp(2j * np.pi * (an.FY[None] * ry[:, None, None] + an.FX[None] * rx[:, None, None])).astype(
                np.complex64)
            Cr = (FZ * np.conj(FX)).real
            C_[(Z, X)] = {b: Cr[:, m].sum(1) for b, m in c4an.MASK.items()}
            C_[(Z, X)]['PX'] = {b: (np.abs(FX[:, m]) ** 2).sum(1) for b, m in c4an.MASK.items()}
    rows = []
    for name, (X, Y, Z) in (('f/7.1 over f/8', (B, A, C)), ('null: f/8 repeat over f/8', (C, A, B)),
                            ('f/7.1 over the repeat', (B, C, A))):
        r = dict(what=name, X=X, Y=Y, Z=Z, n_detail=int(det.sum()), n_flat=int(flat.sum()))
        for b in ('B1', 'B2', 'B3'):
            g = C_[(Z, X)][b][det] / C_[(Z, Y)][b][det]
            r['g_' + b] = float(np.median(g))
            r['g_sum_' + b] = float(C_[(Z, X)][b][det].sum() / C_[(Z, Y)][b][det].sum())
        for b in ('B3', 'B4'):
            r['N_' + b] = float(np.median(C_[(Z, X)]['PX'][b][flat]) / np.median(C_[(Z, Y)]['PX'][b][flat]))
        rows.append(r)
        print(json.dumps(r), flush=True)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / ('web-%s.json' % setname)).write_text(json.dumps(rows, indent=1) + '\n')


def highlights(tags):
    """Masters (linear): the share of the band's detail and glint tiles' area above the look's white (G1's
    placement), the glint cores (connected samples over 4 x white in green) and their colour (median R/G, B/G of the
    core samples). Full exports: the share of the subject (visible tiles) at 16-bit code 65535 in any channel and in
    all three (white), and the colour of the clipped samples."""
    from scipy import ndimage
    sel = c4an.load_sel()
    base = json.loads((DEV / 'baseline-G1.json').read_text())
    white = base['white']
    rows = []
    gl = sel['c_glint']
    region = np.zeros((6336, 9504), bool)
    for y, x in zip(sel['ys'][sel['c_detail'] | gl], sel['xs'][sel['c_detail'] | gl]):
        region[y:y + 64, x:x + 64] = True
    vis = np.zeros((6336, 9504), bool)
    for y, x in zip(sel['ys'][sel['vis'] >= 0.75], sel['xs'][sel['vis'] >= 0.75]):
        vis[y:y + 32, x:x + 32] = True
    for t in tags:
        m = tifffile.memmap(str(c4an.RENDER / t / 'master.tiff'))
        g = np.asarray(m[..., 1], dtype=np.float32)
        over = g > white
        core = g > 4 * white
        lab, n = ndimage.label(core & region)
        r = np.asarray(m[..., 0], dtype=np.float32)[core & region]
        b = np.asarray(m[..., 2], dtype=np.float32)[core & region]
        gg = g[core & region]
        row = dict(tag=t, over_white_in_band=float(over[region].mean()), cores_in_band=int(n),
                   core_samples=int((core & region).sum()),
                   core_RG=float(np.median(r / gg)) if n else None, core_BG=float(np.median(b / gg)) if n else None,
                   max_green=float(np.nanmax(g)))
        del m, g
        fp = DEV / ('%s-full.tiff' % t)
        if fp.exists():
            e = tifffile.memmap(str(fp))
            sub = np.asarray(e[..., :3])
            anyc = (sub == 65535).any(-1)
            allc = (sub == 65535).all(-1)
            row['export_any_channel_clipped_visible'] = float(anyc[vis].mean())
            row['export_all_channels_clipped_visible'] = float(allc[vis].mean())
            row['export_any_clipped_in_band'] = float(anyc[region].mean())
            cc = sub[anyc & region].astype(np.float64)
            if len(cc):
                row['export_clipped_mean_rgb'] = (cc.mean(0) / 65535).round(4).tolist()
            del e, sub
        rows.append(row)
        print(json.dumps(row), flush=True)
    RES.mkdir(parents=True, exist_ok=True)
    (RES / 'highlights.json').write_text(json.dumps(rows, indent=1) + '\n')


def fullnoise(tags):
    """Full-size exports, green code / 65535 (display values): median B3 and B4 power of the flat tiles (flat-dim,
    -mid, -bright, ground) and the median B2 power of detail tiles, each over the first tag's. Fooled UP by structure
    left in flat tiles (an aperture changes the blur of the soft parts they lie on) and DOWN by the look's tone curve
    where it compresses (the ground is developed black: its noise is not shown)."""
    sel = c4an.load_sel()
    rows = {}
    for t in tags:
        m = tifffile.memmap(str(DEV / ('%s-full.tiff' % t)))
        g = np.asarray(m[..., 1], dtype=np.float32) / 65535.0
        del m
        r = {}
        for k in ('flat_dim', 'flat_mid', 'flat_bright', 'ground', 'detail'):
            mm = sel['c_' + k]
            F = an.spectra(g, sel['ys'][mm], sel['xs'][mm])
            r[k] = {b: float(np.median((np.abs(F[:, c4an.MASK[b]]) ** 2).sum(1))) for b in ('B2', 'B3', 'B4')}
            r[k]['level'] = float(np.median([g[y:y + 64, x:x + 64].mean() for y, x in zip(sel['ys'][mm], sel['xs'][mm])]))
            del F
        rows[t] = r
        del g
    t0 = tags[0]
    for t in tags:
        print('%-12s ' % t + ' | '.join('%s B3 %.3f B4 %.3f' % (k, rows[t][k]['B3'] / max(rows[t0][k]['B3'], 1e-30),
                                                               rows[t][k]['B4'] / max(rows[t0][k]['B4'], 1e-30))
                                        for k in ('flat_dim', 'flat_mid', 'flat_bright')) +
              ' | detail B2 %.3f' % (rows[t]['detail']['B2'] / rows[t0]['detail']['B2']))
    (RES / ('fullnoise-%s.json' % '-'.join(tags))).write_text(json.dumps(rows, indent=1) + '\n')


if __name__ == '__main__':
    c = sys.argv[1]
    c4an.busy(True)
    try:
        if c == 'prep':
            prep()
        elif c == 'export':
            export(sys.argv[2], own=len(sys.argv) > 3 and sys.argv[3] == 'own')
        elif c == 'web':
            web(*sys.argv[2:6])
        elif c == 'highlights':
            highlights(sys.argv[2:])
        elif c == 'fullnoise':
            fullnoise(sys.argv[2:])
        else:
            raise SystemExit(__doc__)
    finally:
        c4an.busy(False)
