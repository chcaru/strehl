"""Candidate 19, part 2's owed runs: per-arm medians and ranges from extra19.py's cell summaries.
   python -I owed19.py <out folder> [cell ...]"""
import json
import os
import statistics
import sys

out = sys.argv[1]
cells = sys.argv[2:] or ['sweep', 'ladder', 'devmem', 'capround2']


def spread(v):
    v = [x for x in v if isinstance(x, (int, float))]
    if not v:
        return '-'
    return f'{statistics.median(v):.3f} ({min(v):.3f}..{max(v):.3f}, n={len(v)})'


def get(d, path):
    for k in path.split('.'):
        d = d.get(k) if isinstance(d, dict) else None
    return d


FIELDS = {
    'sweep': ['cpu_ms_per_position', 'cpu_ms_per_request', 'cpu_s', 'positions', 'requests_sent', 'wall_s',
              'sweep_seconds', 'memory.peak_wset_mb', 'memory.peak_private_mb'],
    'ladder': [f'summary.{m}.{q}' for m in ('update', 'cost', 'interval') for q in ('p50', 'p95', 'p99')]
    + ['summary.frames', 'memory.peak_wset_mb', 'memory.peak_private_mb'],
    'devmem': ['exit', 'memory.peak_wset_mb', 'memory.peak_private_mb'],
    'capround2': ['before_longest_s', 'after_longest_s', 'before_median_s', 'after_median_s',
                  'desktop_memory.peak_wset_mb', 'desktop_memory.peak_private_mb'],
}
for cell in cells:
    p = os.path.join(out, cell, 'summary.json')
    if not os.path.exists(p):
        continue
    s = json.load(open(p, encoding='utf-8'))
    print(f'== {cell} complete={s.get("complete")} stopped={s.get("stopped")} probe={json.dumps(s.get("idle_probe"))}')
    arms = {}
    for name, r in s['runs'].items():
        arms.setdefault(r.get('arm'), []).append(r)
    for f in FIELDS[cell]:
        print(f'  {f}: ' + '  '.join(f'{a} {spread([get(r, f) for r in rs])}' for a, rs in arms.items()))
    for name, r in s['runs'].items():
        print(f'  {name}: load {get(r, "host_load.before")} -> {get(r, "host_load.after")}'
              + (f' error {r.get("error")}' if r.get('error') else '')
              + (f' words {r.get("held_words")}' if r.get('held_words') else ''))
