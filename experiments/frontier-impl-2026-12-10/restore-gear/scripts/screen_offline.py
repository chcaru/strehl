"""Lane restore-gear, round 5: the store's screen applied offline to every round 2 probe, to count false rejections.

  python screen_offline.py > results/round5/screen-offline.txt

The screen is merge_cmd/restore-gear.rs `screen`, copied: reject when the joint green fit or green's own fit is within
two grid steps (0.004) of 0.400 or 0.900; red's own fit over green's own above 1.10; fewer than 8 effective tiles by
the reference's green power in bins 20-44 (0.20-0.45 cycles/px), (sum p)^2 / sum p^2; green's pooled reference
signal-to-noise from the joint green fit to 0.47 cycles/px (count-weighted) above 1. The fits are round 2's `own`
rows (the engine's functions); the powers and spectra the probes' own. The engine's own verdicts on real renders are
in the record (round 5's renders under the switch).
"""
import gzip
import json
import pathlib

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PZ = HERE.parents[0] / 'results' / 'round2' / 'probes'
OWN = HERE.parents[0] / 'results' / 'round2' / 'own.jsonl'
C = (np.arange(72) + 0.5) * 0.01
_f = np.fft.fftfreq(256)
_b = np.minimum((np.hypot(_f[:, None], _f[None, :]) / 0.01).astype(int), 72)
COUNT = np.bincount(_b.ravel(), minlength=73)[:72].astype(float)


def grid_end(v):
    return v <= 0.408 + 1e-9 or v >= 0.892 - 1e-9


def main():
    own = {}
    for line in OWN.read_text().splitlines():
        r = json.loads(line)
        if r.get('tag') == 'own':
            own[r['probe']] = r
    print('%-8s %5s %7s %7s %6s %6s %6s  %s' % ('probe', 'tiles', 'joint', 'G own', 'R/G', 'n_eff', 'past', 'verdict'))
    for name in sorted(own):
        p = PZ / (name + '.json.gz')
        if not p.exists():
            continue
        v = json.loads(gzip.decompress(p.read_bytes()))
        T = v['tiles']
        if not T:
            continue
        r = own[name]
        joint, ow = r['joint_g'], r['own_fit']
        powers = np.array([np.mean(t['reference'][1]['signal'][20:45]) for t in T])
        powers = np.clip(powers, 0, None)
        neff = powers.sum() ** 2 / max((powers ** 2).sum(), 1e-300) if powers.sum() > 0 else 0.0
        sig = np.mean([t['reference'][1]['signal'] for t in T], axis=0)
        noi = np.mean([t['reference'][1]['noise'] for t in T], axis=0)
        cnt = COUNT  # 2-D frequencies per bin of a 256 px tile, as SpectrumSum::radial counts them
        m = (C >= joint) & (C < 0.47)
        past = float((cnt[m] * sig[m]).sum() / max((cnt[m] * np.maximum(noi[m], 0)).sum(), 1e-30)) if m.any() else None
        reasons = []
        if r['source'] != 'joint' or joint >= 0.88:
            reasons.append('not stored today either (joint fit at its ceiling or refused)')
        if grid_end(joint):
            reasons.append('joint at grid end')
        if ow[1] >= 0.892 - 1e-9:
            reasons.append('green own at grid ceiling')
        if ow[0] / ow[1] > 1.10:
            reasons.append('red/green %.2f' % (ow[0] / ow[1]))
        if neff < 8:
            reasons.append('n_eff %.1f' % neff)
        if past is not None and past > 1.0:
            reasons.append('signal past cutoff %.2f' % past)
        print('%-8s %5d %7.3f %7.3f %6.2f %6.1f %6s  %s' % (
            name, len(T), joint, ow[1], ow[0] / ow[1], neff, '%.2f' % past if past is not None else '-',
            'PASS' if not reasons else 'fail: ' + '; '.join(reasons)))


if __name__ == '__main__':
    main()
