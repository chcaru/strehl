"""Session 2B: the lamp plug's answers with the lamp lit, at its 17 W state, and off (reads only), and the
plug's voltage against the GPU's own switches (any lane's) in each log.

    python -I compare_off.py LAMPLOG.jsonl READLOG.jsonl OUT.json

Drop-out: a 2 s sample with no answer within 1.5 s. The voltage line is the root's line applied to any
switch of the GPU's power by 100 W or more within 2 to 6 s (uncontrolled; the PC's other lanes).
"""
import json
import sys

import numpy as np


def load(p):
    return [json.loads(x) for x in open(p) if '"ok"' in x]


def answers(rows):
    n = len(rows)
    bad = sum(1 for r in rows if not r['ok'])
    ms = np.array([r['ms'] for r in rows if r['ok']])
    return {'samples': n, 'unanswered': bad, 'rate': round(bad / n, 4) if n else None,
            'latency_median_ms': float(np.median(ms)) if len(ms) else None,
            'latency_over_1s': int((ms > 1000).sum()), 'minutes': round((rows[-1]['unix'] - rows[0]['unix']) / 60, 1)}


def gpu_switches(rows):
    ok = [r for r in rows if r['ok'] and r['gpu_w'] is not None]
    t = np.array([r['unix'] for r in ok])
    v = np.array([r['v'] for r in ok])
    g = np.array([r['gpu_w'] for r in ok])
    out, last = [], -1e9
    for i in range(len(t)):
        if t[i] - last < 20:
            continue
        back = (t >= t[i] - 6) & (t <= t[i] - 1.5)
        if not back.any():
            continue
        dg = g[i] - g[back].min() if g[i] - g[back].min() >= 100 else (g[i] - g[back].max() if g[back].max() - g[i] >= 100 else 0)
        if dg == 0:
            continue
        pre = v[(t >= t[i] - 26) & (t < t[i] - 4)]
        post = v[(t >= t[i] - 0.01) & (t <= t[i] + 4)]
        if len(pre) and len(post):
            d = float(post.mean() - pre.mean())
            kind = 'on' if dg > 0 else 'off'
            out.append({'unix': round(float(t[i]), 1), 'kind': kind, 'dGPU_W': round(float(dg), 1), 'dV': round(d, 2),
                        'counted': abs(d) >= 1.0 and ((kind == 'on' and d < 0) or (kind == 'off' and d > 0))})
            last = t[i]
    vv = v
    return out, {'v_min': float(vv.min()), 'v_max': float(vv.max()), 'corr_v_gpu': float(np.corrcoef(v, g)[0, 1])
                 if len(v) > 2 else None, 'gpu_w_range': [float(g.min()), float(g.max())]}


def main():
    lit = load(sys.argv[1])
    off = load(sys.argv[2])
    blown = next((r['unix'] for r in lit if r['ok'] and r['w'] is not None and r['w'] < 100 and r['unix'] > lit[0]['unix'] + 30), None)
    t_lit0 = lit[0]['unix'] + 10
    res = {'lit_199W': answers([r for r in lit if t_lit0 <= r['unix'] < (blown or 1e12)]),
           'lit_17W': answers([r for r in lit if blown and r['unix'] >= blown]) if blown else None,
           'off': answers(off), 'drop_to_17W_unix': blown}
    for name, rows in (('lit', lit), ('off', off)):
        sw, st = gpu_switches(rows)
        res['gpu_switches_' + name] = sw
        res['gpu_counted_' + name] = sum(1 for s in sw if s['counted'])
        res['volts_' + name] = st
    cams = [r['cam'] for r in lit + off if 'cam' in r]
    res['camera_plug'] = {'reads': len(cams), 'unanswered': sum(1 for c in cams if not c['ok']),
                          'watts': sorted(set(c['w'] for c in cams if c['ok'])),
                          'rssi': sorted(set(c['rssi'] for c in cams if c['ok']))}
    open(sys.argv[3], 'w').write(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


if __name__ == '__main__':
    main()
