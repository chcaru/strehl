"""Optics lane, parts 1 and 2: read the restoration's measured spectra (STREHL_OPTICAL_RESTORE_DUMP).

  python dump_analyse.py <dump.json> [--fc <green physical cutoff>] [--field] [--tiles]

Per channel (R, G, B): the pooled reference-frame signal and noise by frequency, the engine's own
fit, and the object spectrum each model implies, O(f) = S_ref(f) / [MTF_diff(f / fc) sinc(f)]^2, for
the engine's cutoff and for a physical one (--fc for green; red and blue by 535/600 and 535/465).
A right model leaves O a smooth power law; a wrong cutoff bends it near the cutoff. Also the share
of "signal" past the physical cutoff, where no optical signal can be.

--field: per tile, the reference signal's B2/B1 and B3/B2 power ratios and the radial-against-
tangential sector ratio, by image radius and quadrant (the object differs by tile: only trends over
many tiles mean anything, and a subject whose texture changes with radius fools it).
--tiles: per tile peak, clipping counts and the tile's own high-ring share, to see which tiles carry
out-of-band power.
"""
import json
import sys

import numpy as np

LAMBDA = (600.0, 535.0, 465.0)
H, W = 6336, 9504


def mtf_diff(s):
    s = np.clip(s, 0, 1)
    return (2 / np.pi) * (np.arccos(s) - s * np.sqrt(1 - s * s))


def band(c, v, lo, hi):
    m = (c >= lo) & (c < hi)
    return float(np.sum(np.array(v)[m]))


def main():
    D = json.load(open(sys.argv[1]))
    c = np.array(D['centres'])
    fcg = float(sys.argv[sys.argv.index('--fc') + 1]) if '--fc' in sys.argv else None
    ch = D['channels']
    print('tiles', D['tiles'], 'bins', len(c), 'bin width %.3f' % (c[1] - c[0]))
    for k, name in enumerate('RGB'):
        print('%s: fitted %.3f rms %.4f cube-root %s' % (name, ch[k]['fitted_cutoff'], ch[k]['fit_rms'], ch[k]['cube_root_cutoff']))
    print('--- pooled reference spectra (signal, noise), per channel; merged halves signal / reference signal (the blend transfer squared)')
    print('   f      ' + '   '.join('%-34s' % n for n in 'RGB'))
    for f0 in np.arange(0.05, 0.50, 0.02):
        m = (c >= f0 - 0.01) & (c < f0 + 0.01)
        row = '  %.2f  ' % f0
        for k in range(3):
            s, n = np.sum(np.array(ch[k]['ref_signal'])[m]), np.sum(np.array(ch[k]['ref_noise'])[m])
            so = np.sum(np.array(ch[k]['out_signal'])[m])
            row += '%10.3e %10.3e  %5.2f      ' % (s, n, so / s if s > 0 else np.nan)
        print(row)
    if fcg is not None:
        print('--- implied object spectrum x f^1.2 (flat = a power law of exponent 1.2), engine cutoffs | physical cutoffs (green %.3f)' % fcg)
        for k, name in enumerate('RGB'):
            fe = ch[k]['fitted_cutoff']
            fp = fcg * 535.0 / LAMBDA[k]
            sig = np.array(ch[k]['ref_signal'])
            row_e, row_p = [], []
            for f0 in np.arange(0.07, 0.48, 0.04):
                m = (c >= f0 - 0.02) & (c < f0 + 0.02)
                s = sig[m].sum() / m.sum() / f0          # power per unit area of the frequency plane
                he = (mtf_diff(f0 / fe) * np.sinc(f0)) ** 2
                hp = (mtf_diff(f0 / fp) * np.sinc(f0)) ** 2
                row_e.append(s / he * f0 ** 2.2 if he > 1e-5 else np.nan)
                row_p.append(s / hp * f0 ** 2.2 if hp > 1e-5 else np.nan)
            ne, npv = row_e[1], row_p[1]
            print('  %s own fit %.3f: ' % (name, fe) + ' '.join('%6.2f' % (v / ne) for v in row_e))
            print('  %s physical %.3f: ' % (name, fp) + ' '.join('%6.2f' % (v / npv) for v in row_p))
            past = sig[(c > fp * 1.03) & (c < 0.49)].sum()
            inb = sig[(c > 0.10) & (c < fp)].sum()
            print('     signal past the physical cutoff (to 0.49) over signal in 0.10..cutoff: %.4f' % (past / inb))
        print('  columns: f = ' + ' '.join('%6.2f' % f for f in np.arange(0.07, 0.48, 0.04)) + '  (normalised at 0.11)')
    T = D.get('tile_records') or []
    if '--tiles' in sys.argv and T:
        print('--- tiles: x0 y0 hot frames  ref peak (R G B)  over-half over-clip  G share of ref signal past 0.40 / 0.10-0.30')
        rows = []
        for t in T:
            g = np.array(t['channels'][1]['ref_signal'])
            r = np.array(t['channels'][0]['ref_signal'])
            past = g[(c > 0.40) & (c < 0.49)].sum() / max(g[(c > 0.10) & (c < 0.30)].sum(), 1e-30)
            pastr = r[(c > 0.40) & (c < 0.49)].sum() / max(r[(c > 0.10) & (c < 0.30)].sum(), 1e-30)
            pk4 = np.max(np.array(t['ref_peak']), axis=0)
            pk = np.array([pk4[0], pk4[1:-1].max(), pk4[-1]]) if len(pk4) >= 3 else np.array([pk4.max()] * 3)
            rows.append((t['hot'], t['x0'], t['y0'], pk, t['ref_over_half'], t['ref_over_clip'], past, pastr, g[(c > 0.10) & (c < 0.30)].sum()))
        hot = sum(1 for r in rows if r[0])
        print('records', len(rows), 'hot', hot)
        for label, sel in (('used', [r for r in rows if not r[0]]), ('hot', [r for r in rows if r[0]])):
            if not sel:
                continue
            pk = np.array([r[3] for r in sel])
            print('  %s: %d tiles; ref peak median R %.2f G %.2f B %.2f of range, max G %.2f; over-half median %d; over-clip median %d; G past-0.40 share median %.4f, R %.4f' % (
                label, len(sel), *np.median(pk, 0), pk[:, 1].max(), np.median([r[4] for r in sel]), np.median([r[5] for r in sel]),
                np.median([r[6] for r in sel]), np.median([r[7] for r in sel])))
        used = [r for r in rows if not r[0]]
        if used:
            pkg = np.array([r[3][1] for r in used])
            pg = np.array([r[6] for r in used])
            pr = np.array([r[7] for r in used])
            wt = np.array([r[8] for r in used])
            for lo, hi in ((0, 0.1), (0.1, 0.25), (0.25, 0.5), (0.5, 0.8), (0.8, 2)):
                m = (pkg >= lo) & (pkg < hi)
                if m.any():
                    print('    used tiles with G ref peak %.2f-%.2f of range: %3d, share of pooled B1-B2 signal %.2f, past-0.40 share G %.4f R %.4f' % (
                        lo, hi, m.sum(), wt[m].sum() / wt.sum(), np.median(pg[m]), np.median(pr[m])))
    if '--field' in sys.argv and T:
        used = [t for t in T if not t['hot']]
        x = np.array([t['x0'] for t in used], float)
        y = np.array([t['y0'] for t in used], float)
        scale = 2.0 if x.max() < W / 2 + 300 else 1.0      # tile origins are on the quad grid when half size
        xc, yc = (x * scale + 128 * scale) - W / 2, (y * scale + 128 * scale) - H / 2
        rad = np.hypot(xc, yc) / np.hypot(W / 2, H / 2)
        ang = np.degrees(np.arctan2(yc, xc)) % 180
        print('--- field (used tiles %d; origin scale x%.0f): radius range %.2f..%.2f' % (len(used), scale, rad.min(), rad.max()))
        for k, name in enumerate('RGB'):
            b1 = np.array([band(c, t['channels'][k]['ref_signal'], 0.06, 0.15) for t in used])
            b2 = np.array([band(c, t['channels'][k]['ref_signal'], 0.15, 0.30) for t in used])
            b3 = np.array([band(c, t['channels'][k]['ref_signal'], 0.30, 0.50) for t in used])
            # sectors: 0, 45, 90, 135 degrees of the frequency vector; the one nearest the tile's radial
            # direction holds detail varying along the radius
            sec = np.array([[band(c, s, 0.15, 0.30) for s in t['channels'][k]['ref_signal_sectors']] for t in used])
            ir = (np.round(ang / 45).astype(int)) % 4
            it = (ir + 2) % 4
            radial = sec[np.arange(len(used)), ir]
            tang = sec[np.arange(len(used)), it]
            row = '  %s  ' % name
            for lo, hi in ((0, 0.35), (0.35, 0.55), (0.55, 0.75), (0.75, 1.01)):
                m = (rad >= lo) & (rad < hi) & (b1 > 0) & (b2 > 0)
                if m.sum() < 4:
                    row += '      -  (%2d)                ' % m.sum()
                    continue
                row += 'B2/B1 %.3f B3/B2 %.3f r/t %.2f (%2d)   ' % (np.median(b2[m] / b1[m]), np.median(b3[m] / b2[m]), np.median(radial[m] / np.maximum(tang[m], 1e-30)), m.sum())
            print(row)
        print('  radius bins 0-0.35, 0.35-0.55, 0.55-0.75, 0.75-1; r/t = B2 power of radially varying detail over tangentially varying')


if __name__ == '__main__':
    main()
