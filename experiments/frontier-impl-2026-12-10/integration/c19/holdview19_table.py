"""Candidate 19: the hold-view cell's table (holdview19.py): per case and arm, the medians and ranges of update,
frame cost and interval p50/p95/p99, and peak memory.   python -I holdview19_table.py <last-holdview folder>"""
import json
import os
import statistics
import sys

root = sys.argv[1]


def spread(v):
    v = [x for x in v if isinstance(x, (int, float))]
    if not v:
        return '-'
    return f'{statistics.median(v):.3f} ({min(v):.3f}..{max(v):.3f})'


for case in ('p350-in', 'p350-out', 'p1500-in', 'p1500-out'):
    p = os.path.join(root, case, 'summary.json')
    if not os.path.exists(p):
        continue
    s = json.load(open(p, encoding='utf-8'))
    caps = ((s.get('plan_view') or {}).get('words') or {}).get('caps')
    print(f'== {case} complete={s.get("complete")} stopped={s.get("stopped")} probe={json.dumps(s.get("idle_probe"))}')
    print(f'   plan {s.get("host", {}).get("planned")} planes; highlight {json.dumps(s.get("host", {}).get("highlight"))}')
    print(f'   cap lines: {json.dumps(caps)[:300]}')
    arms = {}
    for name, r in s['runs'].items():
        arms.setdefault(r['arm'], []).append(r)
    for metric in ('update', 'cost', 'interval'):
        for q in ('p50', 'p95', 'p99'):
            print(f'   {metric:8} {q}: ' + '  '.join(
                f'{a} {spread([((r.get("summary") or {}).get(metric) or {}).get(q) for r in rs])}'
                for a, rs in arms.items()))
    print('   frames: ' + '  '.join(f'{a} {[(r.get("summary") or {}).get("frames") for r in rs]}' for a, rs in arms.items()))
    print('   memory wset/private: ' + '  '.join(
        f'{a} {spread([r["memory"].get("peak_wset_mb") for r in rs])} / {spread([r["memory"].get("peak_private_mb") for r in rs])}'
        for a, rs in arms.items()))
    print('   exits: ' + '  '.join(f'{a} {[r.get("exit") for r in rs]}' for a, rs in arms.items()))
