"""Lane frame-blur, round 16: the timing run's figures, cell by cell, from its results.jsonl and render logs.

  python r16_analyse.py <timing out dir>

Counted runs only (exit 0, not marked under load, not the cold run). Per cell, stack and fold: the arms' medians and
ranges of the wall time, of each render pass's `total` and `fold trace` seconds, and of the peaks; the masters per arm;
and auto against off and against c10 (median difference, its range over every pairing of counted runs, and per cent
of the comparison arm's median).
"""
import collections
import json
import pathlib
import re
import statistics
import sys

out = pathlib.Path(sys.argv[1])
rows = [json.loads(l) for l in (out / 'results.jsonl').open(encoding='utf-8') if l.strip()]


def counted(r):
    return r.get('exit') == 0 and not r.get('not_counted') and r.get('arm') != 'cold'


def passes(tag):
    log = (out / 'renders' / tag / 'render.log').read_text(encoding='utf-8', errors='replace').splitlines()
    totals = [float(re.match(r'total\s+:\s+([\d.]+) s', l).group(1)) for l in log if re.match(r'total\s+:\s+[\d.]+ s', l)]
    folds = [float(re.match(r'fold trace\s+:\s+([\d.]+) s', l).group(1)) for l in log
             if re.match(r'fold trace\s+:\s+[\d.]+ s', l)]
    return totals, folds


def stats(v):
    return '%.3f (%.3f to %.3f, n %d)' % (statistics.median(v), min(v), max(v), len(v)) if v else '-'


def diff(a, b):
    if not a or not b:
        return '-'
    d = [x - y for x in a for y in b]
    m = statistics.median(b)
    return '%+.3f s (%+.1f %%; pairings %+.3f to %+.3f)' % (statistics.median(d), 100 * statistics.median(d) / m,
                                                          min(d), max(d))


groups = collections.OrderedDict()
for r in rows:
    if r.get('cell') in ('A', 'B', 'C'):
        groups.setdefault((r['cell'], r['stack'], r.get('fold', '-')), []).append(r)
for (cell, stack, fold), rs in groups.items():
    print('== %s, %s, %s' % (cell, stack, fold))
    cold = [r for r in rs if r.get('arm') == 'cold']
    for c in cold:
        print('  cold (not counted): wall %s s%s' % (c.get('wall_s'), (', passes %s' % (passes(c['tag'])[0],))
                                                       if cell != 'A' and c.get('exit') == 0 else ''))
    nc = [r for r in rs if r.get('arm') != 'cold' and not counted(r)]
    for r in nc:
        print('  NOT COUNTED %s rep %s: %s' % (r['arm'], r.get('rep'), r.get('not_counted') or r.get('note') or r.get('exit')))
    by = {a: [r for r in rs if r.get('arm') == a and counted(r)] for a in ('off', 'auto', 'c10')}
    metric = {}
    for a, rr in by.items():
        m = dict(wall=[r['wall_s'] for r in rr], private=[r['peak_private_gb'] for r in rr],
                 wset=[r['peak_wset_gb'] for r in rr])
        if cell == 'A':
            m['check'] = [r['check_s'] for r in rr]
            m['measure'] = [r['smear_s'] for r in rr if r['smear_s'] is not None]
        else:
            p = [passes(r['tag']) for r in rr]
            for k in range(2):
                m['pass%d_total' % (k + 1)] = [t[k] for t, _ in p if len(t) > k]
                m['pass%d_fold' % (k + 1)] = [f[k] for _, f in p if len(f) > k]
            m['masters'] = sorted({r['master'][:16] for r in rr if r.get('master')})
            m['moved'] = sorted({r['moved_lines'] for r in rr})
        metric[a] = m
        print('  %s: %s' % (a, '; '.join('%s %s' % (k, stats(v) if k not in ('masters', 'moved') else v)
                                         for k, v in m.items())))
    keys = [k for k in metric.get('auto', {}) if k not in ('masters', 'moved')]
    for k in keys:
        print('  %s: auto - off %s; auto - c10 %s' % (k, diff(metric['auto'][k], metric['off'].get(k)),
                                                     diff(metric['auto'][k], metric['c10'].get(k))))
    if cell != 'A':
        ms = {a: metric[a].get('masters') for a in metric}
        print('  masters agree across arms: %s %s' % (len({tuple(v) for v in ms.values() if v}) == 1, ms))
for r in rows:
    if r.get('cell') in ('D1', 'D2'):
        print('== %s %s' % (r['cell'], {k: r.get(k) for k in ('stack', 'desktop', 'arm', 'rep', 'exit', 'lines',
                                                               'not_counted')}))
