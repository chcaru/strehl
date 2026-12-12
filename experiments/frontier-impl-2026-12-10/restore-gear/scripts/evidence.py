"""Lane restore-gear, round 3, design item 2: an evidence measure that predicts a cutoff fit's error.

  python evidence.py > results/round3/evidence.txt

Per probe (results/round2/probes/*.json.gz, round 2's renders): the stack's own green-own and joint cutoff fits on
all its usable tiles (`restore-gear-probe own`), their bootstrap spread over the stack's own tiles (200 resamples
with replacement, `boot`; half the 16-84 % range over the full fit), and the effective number of tiles of the
reference's green power in 0.20-0.45 cycles/px, n_eff = (sum p)^2 / sum p^2 (one tile holding all the power reads
1). Then, per family of one gear and focus, the left-out error: the stack's own fit against the others'
inverse-variance mean (variance = the others' own bootstrap variance), over that mean. A good evidence measure
predicts the left-out error: |error| / bootstrap SD should stay near 1 to 2.
"""
import gzip
import json
import pathlib
import subprocess

import numpy as np

HERE = pathlib.Path(__file__).resolve().parent
PZ = HERE.parents[0] / 'results' / 'round2' / 'probes'
TMP = pathlib.Path('C:/strehl-scratch/impl/restore-gear/probes')
TMP.mkdir(parents=True, exist_ok=True)
TOOL = 'C:/strehl-scratch/impl/restore-gear/bin/restore-gear-probe.exe'
FAM = {'F1 56 360': ['prod', 'b1', 'b5', 'b6', 'b3', 'b4', 'b2', 'b7', 'g'],
       'F2 59 800': ['held', 'furn', 'dn1', 'dn2', 'dn3', 'dn4']}


def probe(name):
    p = TMP / (name + '.json')
    if not p.exists():
        src = PZ / (name + '.json.gz')
        if not src.exists():
            return None
        p.write_bytes(gzip.decompress(src.read_bytes()))
    return p


def run(args):
    out = subprocess.run([TOOL] + args, capture_output=True, text=True, check=True).stdout
    return [json.loads(x) for x in out.splitlines() if x.strip()]


def spread(v):
    return (np.percentile(v, 84) - np.percentile(v, 16)) / 2


def neff(path):
    v = json.loads(path.read_text())
    p = np.array([np.mean(t['reference'][1]['signal'][20:45]) for t in v['tiles']])
    p = np.clip(p, 0, None)
    return float(p.sum() ** 2 / max((p ** 2).sum(), 1e-300)) if p.sum() > 0 else 0.0


rows = {}
for fam, names in FAM.items():
    for n in names:
        for arm in ('A', 'C'):
            path = probe('%s-%s' % (n, arm))
            if path is None:
                continue
            own = run(['own', str(path)])[0]
            if own['tiles'] < 1:
                continue
            b = run(['boot', str(path), '200', '7'])
            jg = np.array([x['joint_g'] for x in b])
            og = np.array([x['own_g'] for x in b])
            rows[(fam, n, arm)] = dict(tiles=own['tiles'], mass=own['mass'], joint=own['joint_g'], own=own['own_fit'][1],
                                       sd_joint=spread(jg) / own['joint_g'], sd_own=spread(og) / own['own_fit'][1],
                                       neff=neff(path))

print('%-10s %-5s %-3s %5s %6s %5s | %6s %7s %7s | %6s %7s %7s' % (
    'family', 'stack', 'arm', 'tiles', 'n_eff', 'mass', 'joint', 'boot sd', 'loo err', 'G own', 'boot sd', 'loo err'))
for fam in FAM:
    for arm in ('A', 'C'):
        keys = [k for k in rows if k[0] == fam and k[2] == arm]
        for k in keys:
            r = rows[k]
            out = []
            for key, sdk in (('joint', 'sd_joint'), ('own', 'sd_own')):
                others = [rows[o] for o in keys if o != k and rows[o][sdk] > 0]
                if not others:
                    out.append(float('nan'))
                    continue
                w = np.array([1 / (o[sdk] * o[key]) ** 2 for o in others])
                mean = float((w * np.array([o[key] for o in others])).sum() / w.sum())
                out.append((r[key] - mean) / mean)
            r['loo_joint'], r['loo_own'] = out
            print('%-10s %-5s %-3s %5d %6.1f %5.1f | %6.3f %6.1f%% %+6.1f%% | %6.3f %6.1f%% %+6.1f%%' % (
                fam, k[1], arm, r['tiles'], r['neff'], r['mass'], r['joint'], 100 * r['sd_joint'], 100 * r['loo_joint'],
                r['own'], 100 * r['sd_own'], 100 * r['loo_own']))
z = [(abs(r['loo_own']) / r['sd_own'], r['tiles'], r['neff']) for r in rows.values() if r['sd_own'] > 0 and np.isfinite(r['loo_own'])]
zj = [(abs(r['loo_joint']) / r['sd_joint'], r['tiles'], r['neff']) for r in rows.values() if r['sd_joint'] > 0 and np.isfinite(r['loo_joint'])]
for lab, zz in (('green own', z), ('joint', zj)):
    a = np.array([x[0] for x in zz])
    print('%s: |left-out error| / bootstrap SD: median %.2f, 90th percentile %.2f, max %.2f over %d stack arms' % (
        lab, np.median(a), np.percentile(a, 90), a.max(), len(a)))
