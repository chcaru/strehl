"""R2/R3: what an exposure of 1/8 to 1 s loses inside itself at closest focus, against a frozen 1/30 s
group, and the signal-to-noise it gains. The audit's shared unit (pair_cross / pair_auto per 256 px
tile, bands B1 0.06-0.15, B2 0.15-0.30, B3 0.30-0.50 cy/px).

  python r2-analyse.py <r2.json> <reduced root> <out.json> [--classes classes.json --cls pla]

Per position block: the tiles used are those with no clipped sample in ANY group of the block (clip
matched: the 1 s groups' clipped razor and glints are out for every exposure) and, in the block's
mean frozen group, B1 signal above 8x its noise (subject texture). For each round r, each long group
L (1/8, 1/4, 1/2, 1 s at ISO 100) is compared with the mean of the frozen groups (1/30 s, ISO 800) of
round r and r+1, which bracket it in time (r alone for the last round): kept = sum over tiles of S_L
over sum of S_frozen (ratio of sums: per-tile ratios of noisy cross powers are biased). Mean over
rounds, its standard error over rounds; then over positions. SNR of one group = sum S / sum N over the
same tiles. Placebos: frozen r against frozen r+1 and each long exposure r against r+1 (must read 1).
Member placement: rms of each group's member residuals (register.py, G1/G2 global), per exposure.
"""
import argparse
import json
import pathlib

import numpy as np

BN = ('B1', 'B2', 'B3')


def load_run(root, pos, folder):
    d = pathlib.Path(root) / ('p%d' % pos) / pathlib.Path(folder).name
    G = json.load(open(d / 'groups.json'))
    out = []
    for i, g in enumerate(G):
        f = d / ('%04d.npz' % i)
        if f.exists():
            z = np.load(f)
            # bands.py already divides each tile's power by its level squared: S is contrast power
            out.append({'S': z['pair_cross'], 'Sc': z['pair_cross'], 'N': z['pair_auto'] - z['pair_cross'], 'CF': z['clip_frac'],
                        'res': z['res_global'], 'shutter': g.get('shutter'), 'iso': g.get('iso')})
        else:
            out.append(None)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('r2')
    ap.add_argument('root')
    ap.add_argument('out')
    a = ap.parse_args()
    blocks = json.load(open(a.r2))['blocks']
    res = {'blocks': []}
    allk = {}
    for blk in blocks:
        pos = blk['position']
        rounds = {}
        for run in blk['runs']:
            if not (pathlib.Path(a.root) / ('p%d' % pos) / pathlib.Path(run['folder']).name / 'groups.json').exists():
                res.setdefault('not_reduced', []).append(run['folder'])
                continue
            gs = load_run(a.root, pos, run['folder'])
            rounds.setdefault(run['round'], {})[run['tag']] = (run, gs)
        R = sorted(rounds)
        groups = [g for r in R for tag in rounds[r] for g in rounds[r][tag][1] if g is not None]
        if not groups:
            continue
        clip_any = np.any(np.stack([g['CF'] for g in groups]) > 0, 0)
        frozen = [rounds[r]['frozen'][1][0] for r in R if 'frozen' in rounds[r] and rounds[r]['frozen'][1][0] is not None]
        Sf = np.mean([g['S'] for g in frozen], 0)
        Nf = np.mean([g['N'] for g in frozen], 0)
        tiles = ~clip_any & (Sf[..., 0] > 8 * Nf[..., 0] / np.sqrt(len(frozen)))
        brow = {'position': pos, 'tiles': int(tiles.sum()), 'rounds': len(R), 'exposures': {}}

        def ssum(g):
            return g['S'][tiles].sum(0)

        def nsum(g):
            return g['N'][tiles].sum(0)

        def csum(g):
            return g['Sc'][tiles].sum(0)

        kept = {}
        snr = {}
        place = {}
        plac_long = {}
        plac_frozen = []
        for ri, r in enumerate(R):
            fr = [rounds[q]['frozen'][1][0] for q in R[ri:ri + 2] if 'frozen' in rounds[q] and rounds[q]['frozen'][1][0] is not None]
            if not fr or 'long' not in rounds[r]:
                continue
            ref = np.mean([csum(g) for g in fr], 0)
            snr.setdefault('1/30 s ISO 800', []).append(ssum(fr[0]) / nsum(fr[0]))
            place.setdefault('1/30 s ISO 800', []).append(float(np.sqrt(np.mean(fr[0]['res'] ** 2))))
            if len(fr) == 2:
                plac_frozen.append(csum(fr[1]) / csum(fr[0]))
            run, gs = rounds[r]['long']
            for code, g in zip(run['shutter_codes'], gs):
                if g is None:
                    continue
                t = (code >> 16) / (code & 0xFFFF)
                key = '%g s' % t
                kept.setdefault(key, []).append(csum(g) / ref)
                snr.setdefault(key, []).append(ssum(g) / nsum(g))
                place.setdefault(key, []).append(float(np.sqrt(np.mean(g['res'] ** 2))))
                if ri + 1 < len(R) and 'long' in rounds[R[ri + 1]]:
                    run2, gs2 = rounds[R[ri + 1]]['long']
                    g2 = gs2[run2['shutter_codes'].index(code)] if code in run2['shutter_codes'] else None
                    if g2 is not None:
                        plac_long.setdefault(key, []).append(csum(g2) / csum(g))
        # primary (stable when one group's B3 is near the noise): ratio of means over the block,
        # mean of every long group of one exposure over the mean of every frozen group
        fz_mean = np.mean([csum(g) for g in frozen], 0)
        by_exp = {}
        for r in R:
            if 'long' not in rounds[r]:
                continue
            run, gs = rounds[r]['long']
            for code, g in zip(run['shutter_codes'], gs):
                if g is not None:
                    by_exp.setdefault('%g s' % ((code >> 16) / (code & 0xFFFF)), []).append(csum(g))
        rng = np.random.default_rng(0)
        fz_all = np.array([csum(g) for g in frozen])
        for key, v in by_exp.items():
            v = np.array(v)
            boots = []
            for _ in range(400):
                a_ = v[rng.integers(0, len(v), len(v))].mean(0)
                b_ = fz_all[rng.integers(0, len(fz_all), len(fz_all))].mean(0)
                boots.append(a_ / b_)
            boots = np.array(boots)
            brow.setdefault('kept_ratio_of_means', {})[key] = {bn: [round(float(v.mean(0)[b] / fz_mean[b]), 4), round(float(boots[:, b].std()), 4)]
                                                              for b, bn in enumerate(BN)}
            allk.setdefault('rom ' + key, []).append(v.mean(0) / fz_mean)
        half = len(fz_all) // 2
        if half >= 2:
            brow['placebo_frozen_first_vs_second_half'] = {bn: round(float(fz_all[half:].mean(0)[b] / fz_all[:half].mean(0)[b]), 4)
                                                           for b, bn in enumerate(BN)}
        for key in sorted(set(kept) | set(snr), key=lambda k: (k != '1/30 s ISO 800', float(k.split()[0]) if k[0] != '1' or '/' not in k else 0)):
            row = {}
            if key in kept:
                v = np.array(kept[key])
                row['kept'] = {bn: [round(float(v[:, b].mean()), 4), round(float(v[:, b].std(ddof=1) / np.sqrt(len(v))), 4)] for b, bn in enumerate(BN)}
                allk.setdefault(key, []).append(v.mean(0))
            s = np.array(snr[key])
            row['snr_one_group'] = {bn: round(float(np.median(s[:, b])), 3) for b, bn in enumerate(BN)}
            row['member_rms_px'] = round(float(np.median(place[key])), 3)
            if key in plac_long:
                v = np.array(plac_long[key])
                row['placebo_next_round'] = {bn: [round(float(v[:, b].mean()), 4), round(float(v[:, b].std(ddof=1) / np.sqrt(len(v))), 4)] for b, bn in enumerate(BN)}
            row['n'] = len(s)
            brow['exposures'][key] = row
        if plac_frozen:
            v = np.array(plac_frozen)
            brow['placebo_frozen_next_round'] = {bn: [round(float(v[:, b].mean()), 4), round(float(v[:, b].std(ddof=1) / np.sqrt(len(v))), 4)] for b, bn in enumerate(BN)}
        res['blocks'].append(brow)
        print(json.dumps(brow, indent=1))
    res['over_positions'] = {k: {bn: round(float(np.mean([v[b] for v in vs])), 4) for b, bn in enumerate(BN)} for k, vs in allk.items()}
    print('over positions', json.dumps(res['over_positions']))
    pathlib.Path(a.out).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
