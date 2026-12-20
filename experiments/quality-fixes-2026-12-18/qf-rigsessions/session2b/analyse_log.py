"""Session 2B: the lamp plug's log against the PC's load.

    python -I analyse_log.py LAMPLOG.jsonl LOAD.jsonl OUT.json

The line, fixed before the controlled windows were looked at (the root's line): at each switch of my own GPU
load (on or off), dV = mean voltage of the samples in (t, t + 4 s] less the mean of the samples in the 20 s
before the mark, where t is the moment the GPU's power crosses half way (see the anchor below). A switch counts when |dV| >= 1.0 V with the sagging sign (load on: voltage falls; load off:
voltage rises). Three or more of four counted switches mean the PC and the lamp share a sagging circuit.

Steps in the lamp's power: consecutive answered samples whose power differs by 4 W or more. For each, the
voltage and current change over the same two samples; and how many samples the change took (a step whose
next sample moves on by more than 1.5 W in the same direction is counted as spread over two or more).
"""
import json
import sys

import numpy as np


def main():
    rows = [json.loads(x) for x in open(sys.argv[1])]
    loads = [json.loads(x) for x in open(sys.argv[2])] if len(sys.argv) > 3 else []
    out_path = sys.argv[-1]
    recs = [r for r in rows if 'ok' in r]
    t0 = recs[0]['unix']
    ok = [r for r in recs if r['ok'] and r['on']]
    res = {'samples': len(recs), 'answered': sum(r['ok'] for r in recs), 'span_min': (recs[-1]['unix'] - t0) / 60}
    # drop-outs: runs of unanswered samples
    runs, cur = [], None
    for r in recs:
        if not r['ok']:
            if cur is None:
                cur = {'start': r['unix'], 'n': 0, 'errs': []}
            cur['n'] += 1
            cur['errs'].append(r['err'])
            cur['end'] = r['unix']
        elif cur is not None:
            cur['back'] = r['unix']
            runs.append(cur)
            cur = None
    if cur is not None:
        runs.append(cur)
    for d in runs:
        before = [r['rssi'] for r in recs if r['ok'] and d['start'] - 20 <= r['unix'] < d['start']]
        d['rssi_before'] = before
        d['since_start_s'] = round(d['start'] - t0, 1)
        d['length_s'] = round(d.get('back', d['end']) - d['start'], 1)
        d['errs'] = sorted(set(d['errs']))
    res['dropouts'] = runs
    ms = np.array([r['ms'] for r in recs if r['ok']])
    res['latency_ms'] = {'median': float(np.median(ms)), 'p95': float(np.percentile(ms, 95)), 'max': float(ms.max()),
                         'over_1s': int((ms > 1000).sum())}
    rssi = np.array([r['rssi'] for r in ok if r['rssi'] is not None])
    res['rssi'] = {'median': float(np.median(rssi)), 'min': float(rssi.min()), 'max': float(rssi.max())}
    w = np.array([r['w'] for r in ok])
    v = np.array([r['v'] for r in ok])
    a = np.array([r['a'] for r in ok])
    tc = np.array([r['tC'] for r in ok])
    t = np.array([r['unix'] for r in ok])
    lit = t > t0 + 10
    res['watts'] = {'min': float(w[lit].min()), 'max': float(w[lit].max()), 'p5': float(np.percentile(w[lit], 5)),
                    'p95': float(np.percentile(w[lit], 95))}
    res['volts'] = {'min': float(v[lit].min()), 'max': float(v[lit].max()), 'sd': float(v[lit].std()),
                    'p5': float(np.percentile(v[lit], 5)), 'p95': float(np.percentile(v[lit], 95))}
    res['plug_tC'] = {'first': float(tc[0]), 'last': float(tc[-1])}
    res['corr_w_v'] = float(np.corrcoef(w[lit], v[lit])[0, 1])
    res['corr_w_a'] = float(np.corrcoef(w[lit], a[lit])[0, 1])
    # resistance seen by the plug (V / I): a lamp driver changing its draw moves it; a mains sag at a fixed
    # load hardly does (a halogen filament's resistance rises a little with its power)
    res['ohms'] = {'at_high_w': float(np.median((v / a)[lit & (w >= np.percentile(w[lit], 80))])),
                   'at_low_w': float(np.median((v / a)[lit & (w <= np.percentile(w[lit], 20))]))}
    gw = np.array([r['gpu_w'] if r['gpu_w'] is not None else np.nan for r in ok])
    cpu = np.array([r['cpu'] if r['cpu'] is not None else np.nan for r in ok])
    m = lit & ~np.isnan(gw)
    res['corr_v_gpu_w'] = float(np.corrcoef(v[m], gw[m])[0, 1])
    res['corr_w_gpu_w'] = float(np.corrcoef(w[m], gw[m])[0, 1])
    m2 = lit & ~np.isnan(cpu)
    res['corr_v_cpu'] = float(np.corrcoef(v[m2], cpu[m2])[0, 1])
    res['gpu_w_range'] = [float(np.nanmin(gw[m])), float(np.nanmax(gw[m]))]
    # steps in the lamp's power
    steps = []
    for i in range(1, len(ok)):
        if not lit[i - 1] or t[i] - t[i - 1] > 3.0:
            continue
        dw = w[i] - w[i - 1]
        if abs(dw) >= 4.0:
            spread = 1
            j = i + 1
            while j < len(ok) and t[j] - t[j - 1] <= 3.0 and (w[j] - w[j - 1]) * np.sign(dw) > 1.5:
                spread += 1
                j += 1
            steps.append({'s': round(t[i] - t0, 1), 'dW': round(float(dw), 1), 'dV': round(float(v[i] - v[i - 1]), 2),
                          'dA': round(float(a[i] - a[i - 1]), 3), 'samples': spread,
                          'gpu_w_before_after': [float(gw[i - 1]), float(gw[i])]})
    res['steps'] = steps
    res['n_steps'] = len(steps)
    res['steps_dV_abs_median'] = float(np.median([abs(s['dV']) for s in steps])) if steps else None
    # voltage changes against the plug's power, sample to sample
    dv = np.diff(v[lit])
    res['dv_abs'] = {'median': float(np.median(np.abs(dv))), 'p99': float(np.percentile(np.abs(dv), 99)),
                     'max': float(np.abs(dv).max())}
    # the controlled windows
    sw = []
    invalid_before = max([e['invalid_before'] for e in loads if 'invalid_before' in e] or [0])
    for e in loads:
        if e['unix'] < invalid_before:
            continue
        if e.get('event') in ('load begins', 'load ends'):
            sw.append((e['unix'], 'on' if e['event'] == 'load begins' else 'off'))
    checks = []
    for ts_mark, kind in sw:
        # anchor: the first sample after the mark (or 2 s before it) at which the GPU's power has crossed half
        # way from its mean in the 20 s before the mark to its mean 10 to 40 s after it (fixed before the
        # windows were looked at: the render decodes on the CPU for some seconds before the fold loads the GPU)
        # the GPU's power when it moves by more than 50 W; else the CPU load (the render's alignment runs on
        # the CPU first; fixed when the first window showed the GPU idle, still before any voltage was read)
        sig, signame = gw, 'gpu_w'
        g0 = float(np.nanmean(gw[(t >= ts_mark - 20) & (t < ts_mark)]))
        g1 = float(np.nanmean(gw[(t >= ts_mark + 10) & (t <= ts_mark + 40)]))
        if abs(g1 - g0) <= 50:
            sig, signame = cpu, 'cpu'
            g0 = float(np.nanmean(cpu[(t >= ts_mark - 20) & (t < ts_mark)]))
            g1 = float(np.nanmean(cpu[(t >= ts_mark + 10) & (t <= ts_mark + 40)]))
        mid = (g0 + g1) / 2
        cand = [i for i in range(len(t)) if t[i] >= ts_mark - 2 and ((sig[i] > mid) if g1 > g0 else (sig[i] < mid))]
        ts = float(t[cand[0]]) - 0.01 if cand else ts_mark
        pre = v[(t >= ts_mark - 20) & (t < min(ts, ts_mark))]
        post = v[(t > ts) & (t <= ts + 4)]
        gpre = gw[(t >= ts - 20) & (t < ts)]
        gpost = gw[(t > ts + 4) & (t <= ts + 30)]
        if len(pre) == 0 or len(post) == 0:
            checks.append({'s': round(ts_mark - t0, 1), 'kind': kind, 'missing': True})
            continue
        d = float(post.mean() - pre.mean())
        counted = abs(d) >= 1.0 and ((kind == 'on' and d < 0) or (kind == 'off' and d > 0))
        checks.append({'s': round(ts - t0, 1), 'anchor_after_mark_s': round(ts - ts_mark, 1), 'kind': kind,
                       'dV': round(d, 2), 'counted': counted, 'anchor_signal': signame,
                       'signal_pre_post': [round(g0, 1), round(g1, 1)],
                       'cpu_pre': round(float(np.nanmean(cpu[(t >= ts_mark - 20) & (t < ts_mark)])), 1),
                       'cpu_post': round(float(np.nanmean(cpu[(t > ts + 4) & (t <= ts + 30)])), 1),
                       'gpu_w_pre': round(float(np.nanmean(gpre)), 1), 'gpu_w_post': round(float(np.nanmean(gpost)), 1),
                       'w_pre': round(float(w[(t >= ts - 20) & (t < ts)].mean()), 1),
                       'w_post': round(float(w[(t > ts) & (t <= ts + 30)].mean()), 1)})
    res['switches'] = checks
    res['counted'] = sum(1 for c in checks if c.get('counted'))
    # natural switches of the GPU by other lanes (uncontrolled): consecutive answered samples whose GPU power
    # moves by 100 W or more; the same line (dV over the next 4 s against the 20 s before, sagging sign)
    nat = []
    last = -1e9
    for i in range(1, len(t)):
        if np.isnan(gw[i]) or np.isnan(gw[i - 1]) or t[i] - last < 20:
            continue
        dg = gw[i] - gw[i - 1]
        if abs(dg) >= 100:
            pre = v[(t >= t[i] - 22) & (t < t[i] - 0.01)]
            post = v[(t >= t[i] - 0.01) & (t <= t[i] + 4)]
            if len(pre) and len(post):
                d = float(post.mean() - pre.mean())
                kind = 'on' if dg > 0 else 'off'
                nat.append({'s': round(t[i] - t0, 1), 'kind': kind, 'dGPU_W': round(float(dg), 1), 'dV': round(d, 2),
                            'counted': abs(d) >= 1.0 and ((kind == 'on' and d < 0) or (kind == 'off' and d > 0))})
                last = t[i]
    res['natural_gpu_switches'] = nat
    res['natural_counted'] = sum(1 for n in nat if n['counted'])
    if nat:
        res['natural_dV_signed_median'] = float(np.median([n['dV'] * (-1 if n['kind'] == 'on' else 1) for n in nat]))
    cams = [r['cam'] for r in recs if 'cam' in r]
    res['camera'] = {'reads': len(cams), 'answered': sum(c['ok'] for c in cams),
                     'watts': sorted(set(c['w'] for c in cams if c['ok'])),
                     'on': sorted(set(str(c['on']) for c in cams if c['ok'])),
                     'rssi': sorted(set(c['rssi'] for c in cams if c['ok'])),
                     'ms_max': max(c['ms'] for c in cams)}
    open(out_path, 'w').write(json.dumps(res, indent=1))
    show = {k: res[k] for k in res if k != 'steps'}
    show['steps_first'] = steps[:30]
    print(json.dumps(show, indent=1))


if __name__ == '__main__':
    main()
