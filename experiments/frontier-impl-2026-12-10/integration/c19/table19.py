"""Candidate 19, part 2: the B-against-N table from a smooth19.py output folder (medians and run-to-run spread).
   python -I table19.py <part2 folder>"""
import glob
import json
import os
import statistics
import sys

out = sys.argv[1]


def load(p):
    try:
        return json.load(open(p, encoding='utf-8'))
    except (OSError, ValueError):
        return None


def spread(vals):
    vals = [v for v in vals if v is not None]
    if not vals:
        return '-'
    return f'{statistics.median(vals):.3f} ({min(vals):.3f}..{max(vals):.3f}, n={len(vals)})'


def harness(cell):
    rows = {}
    for d in sorted(glob.glob(os.path.join(out, cell, '[0-9][0-9]-[BN]'))):
        arm = d[-1]
        r = load(os.path.join(d, 'result.json'))
        if not r:
            continue
        for k, v in flatten(r).items():
            rows.setdefault(k, {'B': [], 'N': []})[arm].append(v)
    return rows


def flatten(r, prefix=''):
    f = {}
    if isinstance(r, dict):
        for k, v in r.items():
            if isinstance(v, (dict, list)):
                f.update(flatten(v, f'{prefix}{k}.'))
            elif isinstance(v, (int, float)) and not isinstance(v, bool):
                f[f'{prefix}{k}'] = v
    elif isinstance(r, list):
        for i, v in enumerate(r):
            f.update(flatten(v, f'{prefix}{i}.'))
    return f


for cell in ('capture', 'develop'):
    print(f'== {cell} (median over each arm\'s runs of each percentile, range in brackets; ms)')
    data = {}
    for d in sorted(glob.glob(os.path.join(out, cell, '[0-9][0-9]-[BN]'))):
        r = load(os.path.join(d, 'result.json'))
        for ph in ((r or {}).get('summary') or {}).get('phases') or []:
            for metric in ('frame_time', 'interval', 'latency'):
                m = ph.get(metric) or {}
                if m.get('n'):
                    for q in ('p50_ms', 'p95_ms', 'p99_ms'):
                        data.setdefault((ph['name'], metric, q), {}).setdefault(d[-1], []).append(m.get(q))
    for k, arms in data.items():
        print(f'  {k[0]:6} {k[1]:11} {k[2]:6}: B {spread(arms.get("B", []))}  N {spread(arms.get("N", []))}')
    s = load(os.path.join(out, cell, 'summary.json')) or {}
    c = s.get(cell) or {}
    print('  compares:', c.get('compares'), 'memory:', json.dumps(c.get('memory')), 'complete:', c.get('complete'))
    print('  probe:', json.dumps(s.get('idle_probe')))

for cell in ('ladder', 'sweep', 'start'):
    s = load(os.path.join(out, cell, 'summary.json')) or {}
    c = s.get(cell) or {}
    print(f'== {cell} complete={c.get("complete")} probe={json.dumps(s.get("idle_probe"))}')
    print('  memory:', json.dumps(c.get('memory')))
    res = c.get('results') or {}
    order = {'sweep': ['B', 'N', 'N', 'B'], 'start': ['on', 'off', 'off', 'on', 'on', 'off']}.get(
        cell, ['B', 'B', 'N', 'N', 'B', 'N', 'N', 'B', 'B', 'N'])
    by = {}
    for n, v in res.items():
        arm = order[int(n)]
        for k, x in flatten(v or {}).items():
            by.setdefault(k, {}).setdefault(arm, []).append(x)
    for k in sorted(by):
        if cell == 'ladder' and not any(w in k for w in ('p50', 'p95', 'p99')):
            continue
        print(f'  {k}: ' + '  '.join(f'{a} {spread(v)}' for a, v in sorted(by[k].items())))

for cell in ('jog', 'stopq', 'calstart', 'logthread', 'capround', 'capround2'):
    s = load(os.path.join(out, cell, 'summary.json'))
    if not s:
        continue
    print(f'== {cell} complete={s.get("complete")} stopped={s.get("stopped")} probe={json.dumps(s.get("idle_probe"))}')
    by = {}
    for name, v in (s.get('runs') or {}).items():
        arm = name.split('-', 1)[1]
        for k, x in flatten(v).items():
            if k.startswith(('journal_bytes', 'posts', 'moves.', 'calibrate.', 'request_logs')):
                continue
            by.setdefault(k, {}).setdefault(arm, []).append(x)
    for k in sorted(by):
        print(f'  {k}: ' + '  '.join(f'{a} {spread(v)}' for a, v in sorted(by[k].items())))
    for name, v in (s.get('runs') or {}).items():
        extra = {k: v.get(k) for k in ('command_error', 'refused', 'registry_keys_at_cap', 'held_words', 'error')
                 if v.get(k)}
        if extra:
            print(f'  {name}: {json.dumps(extra)[:400]}')
