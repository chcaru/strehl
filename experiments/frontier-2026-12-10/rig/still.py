"""Stillness by shutter time: compare repeated four-shot groups taken at one focus position.

  python still.py reduce <tag> [<tag> ...]     run the audit's measure_stack.py on each capture (by tag)
  python still.py table <out.json> <selection tag> <ref tag> <tag> [<tag> ...]

`reduce` writes C:/strehl-scratch/frontier/rig/m/<tag>/NNNN.npz (the audit capture lane's unit: 256 px tiles,
B1/B2/B3 contrast power, signal = cross-spectrum of the G1-member green against the G2-member green,
nominal assembly). `table`: tiles are chosen on the REFERENCE tag alone (B1 signal over 8x its noise in
every reference group, no clipped sample, level over 100 DN-equivalent at ISO 100), then for every tag and
band the ratio of summed signal against the reference tag's summed signal over those tiles, per group and
pooled (bootstrap over tiles), plus the vertical / horizontal split where the npz carries it, the member
residuals (rms over members 2-4 about the group mean, px) and the group-to-group drift.
Contrast power is exposure-free, so a ratio under 1 is detail lost (blur inside the exposure or member
misplacement); the control is the reference tag's own groups against each other (odd against even).
"""
import json
import os
import pathlib
import subprocess
import sys

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
AUDIT = HERE.parents[1] / 'audit-2026-12-08' / 'capture'
CAPS = pathlib.Path('C:/strehl-scratch/frontier/rig/captures.json')
MDIR = pathlib.Path('C:/strehl-scratch/frontier/rig/m')


def by_tag(tag):
    for row in json.loads(CAPS.read_text())['captures']:
        if row['tag'] == tag:
            return row
    raise SystemExit('no capture tagged ' + tag)


def reduce(tags, workers=6):
    env = dict(os.environ, AUDIT_SCRATCH='C:/strehl-scratch/frontier/rig/audit')
    for t in tags:
        row = by_tag(t)
        out = MDIR / t
        out.mkdir(parents=True, exist_ok=True)
        p = subprocess.run([sys.executable, str(AUDIT / 'measure_stack.py'), row['folder'], str(out), '--workers', str(workers)],
                           cwd=str(AUDIT), env=env, capture_output=True, text=True)
        print(t, 'exit', p.returncode, p.stdout.strip().splitlines()[-1:] or '', p.stderr.strip().splitlines()[-2:], flush=True)


def load(tag):
    d = MDIR / tag
    G = json.load(open(d / 'groups.json'))
    recs = []
    for p in sorted(d.glob('[0-9][0-9][0-9][0-9].npz')):
        r = dict(np.load(p))
        r['meta'] = G[int(p.stem)]
        recs.append(r)
    return recs


def summarise(recs):
    """-> signal (groups, ny, nx, 3), noise, level, clip, residual rms per group (y, x), group shift."""
    S = np.stack([r['pair_cross'] for r in recs])
    A = np.stack([r['pair_auto'] for r in recs])
    L = np.stack([r['pair_level'] for r in recs])
    C = np.stack([r['clip_frac'] for r in recs])
    res = np.stack([r['res_global'] for r in recs])          # groups, 3 members, colours, 2
    off = np.concatenate([np.zeros((len(recs), 1, 2)), res.mean(2)], 1)   # member 1 at 0
    off = off - off.mean(1, keepdims=True)
    rms = np.sqrt((off ** 2).mean(1))                          # groups, 2 (y, x)
    worst = np.abs(off).max((1, 2))
    return S, A - S, L, C, rms, worst


def table(out, sel, ref, tags):
    # tiles are chosen on the SELECTION tag (its own ratios are then mildly selected); ratios are against REF
    Q = summarise(load(sel))
    Sq, Nq, Lq, Cq = Q[0], Q[1], Q[2], Q[3]
    R = summarise(load(ref))
    S0, N0, L0, C0 = R[0], R[1], R[2], R[3]
    ok = (Cq.max(0) == 0) & (C0.max(0) == 0) & (Lq.mean(0) > 300) & (Sq[..., 0].min(0) > 8 * np.maximum(Nq[..., 0].mean(0), 1e-12))
    print('selection', sel, 'reference', ref, 'groups', len(S0), 'tiles', int(ok.sum()), 'of', ok.size)
    rng = np.random.default_rng(3)
    idx = np.argwhere(ok)
    res = {'selection': sel, 'reference': ref, 'tiles': int(ok.sum()), 'tags': {}}
    ref_sum = S0[:, ok].sum(1)                                  # groups, 3
    ref_mean = ref_sum.mean(0)
    # control: odd reference groups against even ones
    ctl = S0[1::2][:, ok].sum(1).mean(0) / S0[0::2][:, ok].sum(1).mean(0)
    print('control (reference odd/even groups) B1/B2/B3: %.3f %.3f %.3f' % tuple(ctl))
    res['control_odd_even'] = ctl.tolist()
    for t in [ref] + list(tags):
        S, N, L, C, rms, worst = summarise(load(t))
        good = ok & (C.max(0) == 0)
        ii = np.argwhere(good)
        per_group = S[:, good].sum(1) / S0[:, good].sum(1).mean(0)       # groups, 3
        pooled = per_group.mean(0)
        boots = []
        for _ in range(300):
            pick = ii[rng.integers(0, len(ii), len(ii))]
            a = S[:, pick[:, 0], pick[:, 1]].sum(1).mean(0)
            b = S0[:, pick[:, 0], pick[:, 1]].sum(1).mean(0)
            boots.append(a / b)
        lo, hi = np.percentile(boots, [5, 95], axis=0)
        snr = (S[:, good].sum(1) / np.maximum(N[:, good].sum(1), 1e-30)).mean(0)
        row = by_tag(t)
        res['tags'][t] = {'iso': row['iso'], 'shutter_s': row['shutters_s'][0], 'groups': len(S), 'tiles': int(good.sum()),
                          'ratio': pooled.tolist(), 'lo': lo.tolist(), 'hi': hi.tolist(), 'per_group': per_group.tolist(),
                          'snr_one_group': snr.tolist(), 'member_rms_y_x': rms.mean(0).tolist(), 'member_worst': worst.tolist(),
                          'level_dn': float(L[:, good].mean())}
        print('%-18s ISO %-5s %5.2f s  B1 %.3f [%.3f,%.3f]  B2 %.3f [%.3f,%.3f]  B3 %.3f [%.3f,%.3f] | SNR %.0f/%.1f/%.2f | member rms y %.3f x %.3f worst %.2f | level %.0f DN'
              % (t, row['iso'], row['shutters_s'][0], pooled[0], lo[0], hi[0], pooled[1], lo[1], hi[1], pooled[2], lo[2], hi[2],
                 snr[0], snr[1], snr[2], rms.mean(0)[0], rms.mean(0)[1], worst.max(), L[:, good].mean()))
        print('     per group B2:', ' '.join('%.3f' % v for v in per_group[:, 1]), '| B3:', ' '.join('%.3f' % v for v in per_group[:, 2]),
              '| worst member px:', ' '.join('%.2f' % v for v in worst))
    pathlib.Path(out).write_text(json.dumps(res, indent=1))


if __name__ == '__main__':
    if sys.argv[1] == 'reduce':
        reduce(sys.argv[2:])
    else:
        table(sys.argv[2], sys.argv[3], sys.argv[4], sys.argv[5:])
