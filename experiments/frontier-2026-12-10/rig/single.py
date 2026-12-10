"""Blur inside one exposure, from ONE member of each group (free of drift between members).

    python single.py <out.json> <selection tag> <ref tag> <tag> [<tag> ...]

Tiles as still.py's table (chosen on the selection tag: no clipped sample, level over 300 DN, B1 signal of the
nominally assembled pair over 8x its noise in every group). Per tag: the cross-spectrum of one member's two
green lattices (`lat_cross`: B1, B2 below 0.25 cycles/px, and the rest, which is not used), summed over the
tiles, per group, over the reference tag's mean. Mean over groups and the standard error.
Control: the reference tag's odd groups over its even groups.
"""
import json
import pathlib
import sys

import numpy as np

import still


def lat(tag):
    recs = still.load(tag)
    return np.stack([r['lat_cross'] for r in recs]), np.stack([r['lat_auto'] for r in recs]), np.stack([r['clip_frac'] for r in recs])


def main(out, sel, ref, tags):
    Q = still.summarise(still.load(sel))
    Sq, Nq, Lq, Cq = Q[0], Q[1], Q[2], Q[3]
    S0, A0, C0 = lat(ref)
    ok = (Cq.max(0) == 0) & (C0.max(0) == 0) & (Lq.mean(0) > 300) & (Sq[..., 0].min(0) > 8 * np.maximum(Nq[..., 0].mean(0), 1e-12))
    ref_mean = S0[:, ok].sum(1).mean(0)
    ctl = S0[1::2][:, ok].sum(1).mean(0) / S0[0::2][:, ok].sum(1).mean(0)
    print('selection', sel, 'reference', ref, 'tiles', int(ok.sum()), 'control odd/even B1 %.3f B2 %.3f' % (ctl[0], ctl[1]))
    res = {'selection': sel, 'reference': ref, 'tiles': int(ok.sum()), 'control_odd_even': ctl.tolist(), 'tags': {}}
    for t in [ref] + list(tags):
        S, A, C = lat(t)
        good = ok & (C.max(0) == 0)
        per = S[:, good].sum(1) / S0[:, good].sum(1).mean(0)
        m, se = per.mean(0), per.std(0, ddof=1) / np.sqrt(len(per))
        snr = (S[:, good].sum(1) / np.maximum((A - S)[:, good].sum(1), 1e-30)).mean(0)
        res['tags'][t] = {'groups': len(per), 'tiles': int(good.sum()), 'ratio': m.tolist(), 'se': se.tolist(),
                          'per_group': per.tolist(), 'snr': snr.tolist()}
        print('%-18s groups %d tiles %d  B1 %.3f +- %.3f  B2 %.3f +- %.3f' % (t, len(per), int(good.sum()), m[0], se[0], m[1], se[1]))
    pathlib.Path(out).write_text(json.dumps(res, indent=1) + '\n')


if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:])
