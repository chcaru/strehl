"""glint-ship lane: medians of time-ship.py's runs, per set and arm, with the trace's post-fold phases.

  python summarize-timings.py <timings.jsonl> [discarded.txt]

Wall time median (all reps), the arm's change against `off` in the same set, the host's CPU load
before each run, overlaps reported after a run, and the master hashes seen per arm. Then, per set,
the median of each `glint trace` / `restore trace` phase and of the fold trace's glint steps.
"""
import collections
import json
import re
import statistics as st
import sys

R = [json.loads(line) for line in open(sys.argv[1]) if line.strip()]
# runs listed in the discard file (`<tag>@<finish time>` a line, # comments) are left out; a rerun
# can carry the same tag, so the finish time names the run
gone = set()
if len(sys.argv) > 2:
    gone = {x.strip() for x in open(sys.argv[2]) if x.strip() and not x.startswith('#')}
R = [r for r in R if '%s@%s' % (r['run'], r['time']) not in gone]
runs = collections.defaultdict(list)
for r in R:
    if r['timed']:
        runs[(r['set'], r['fold'], r['kind'])].append(r)


def phases(r):
    d = collections.defaultdict(float)
    for line in r['trace']:
        m = re.match(r'(glint|restore) trace\s*:\s*(.*?) (\d+) ms$', line)
        if m:
            d[m.group(1) + ': ' + re.sub(r', beside.*', '', m.group(2)).strip()] += float(m.group(3))
        m = re.match(r'^\s+(glint layer: .*?)\s+([\d.]+) s over', line)
        if m:
            d['fold: ' + m.group(1)] = float(m.group(2)) * 1e3
        m = re.match(r'^folded\s*:.* in ([\d.]+) s', line)
        if m:
            d['fold: folded (s x 1000)'] = float(m.group(1)) * 1e3
    return d


print('| Set | Fold | Render | Arm | Runs (s) | Median (s) | Against off | CPU load before (%) | Hashes |')
print('| --- | --- | --- | --- | --- | --- | --- | --- | --- |')
for (s, fold, kind), v in runs.items():
    arms = collections.defaultdict(list)
    for r in v:
        arms[r['arm']].append(r)
    off = st.median(r['wall_s'] for r in arms['off']) if 'off' in arms else None
    for a, rs in arms.items():
        med = st.median(r['wall_s'] for r in rs)
        delta = '' if a == 'off' or off is None else '%+.1f s (%+.1f %%)' % (med - off, 100 * (med / off - 1))
        bad = [r['run'] for r in rs if r['after'] or r['exit']]
        print('| %s | %s | %s | %s | %s | %.1f | %s | %s | %s |%s' % (
            s, fold, kind, a, ', '.join('%.1f' % r['wall_s'] for r in rs), med, delta,
            ', '.join('%.1f' % r['host']['cpu_percent'] for r in rs),
            ', '.join(sorted({(r['master_sha256'] or 'none')[:12] for r in rs})),
            (' OVERLAP/FAIL: ' + ', '.join(bad)) if bad else ''))
print()
for (s, fold, kind), v in runs.items():
    arms = collections.defaultdict(list)
    for r in v:
        arms[r['arm']].append(phases(r))
    keys = sorted(set().union(*[set(p) for ps in arms.values() for p in ps]))
    print('### %s, %s fold, %s render (medians, ms)' % (s, fold, kind))
    print()
    names = [a for a in ('off', 'on', 'uncut') if a in arms]
    print('| Phase | ' + ' | '.join(names) + ' |')
    print('| --- |' + ' --- |' * len(names))
    for k in keys:
        print('| %s | ' % k + ' | '.join('%.0f' % st.median([p.get(k, 0.0) for p in arms[a]]) for a in names) + ' |')
    print()
