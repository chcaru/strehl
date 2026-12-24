"""Rule 51 table of candidate 25 from timing/time25.jsonl: median (lowest to highest) of the clean runs of a cell.
    python -B sum25.py"""
import json, re, statistics as st      # noqa: E401
R = [json.loads(x) for x in open('C:/strehl-scratch/impl/qf-c25/timing/time25.jsonl', encoding='utf-8')]
bad = [(r['tag'], r['stopped'] or ('disturbed' if r['disturbed'] else 'exit %d equal %s' % (r['exit'], r['equal']))) for r in R if r['disturbed'] or r['stopped'] or r['exit'] or r['equal'] is not True]
ok = [r for r in R if r['tag'] not in {t for t, _ in bad} or not (r['disturbed'] or r['stopped'] or r['exit'] or r['equal'] is not True)]
def folds(r): return [float(m.group(1)) for x in r['trace'] if (m := re.match(r'fold trace +: ([\d.]+) s of fold', x))]      # noqa: E302,E704
def part(r, name):      # the last fold's line      # noqa: E302
    v = [float(m.group(1)) for x in r['trace'] if name in x and (m := re.search(r'([\d.]+) s over', x))]
    return v[-1] if v else 0.0
S = lambda v: '%.1f (%.1f to %.1f)' % (st.median(v), min(v), max(v)) if len(v) > 1 else '%.1f' % v[0]      # noqa: E731
cells = {}
for r in ok:
    cells.setdefault((r['fold'], r['stack'], r['case'], r['arm']), []).append(r)
print('| Fold | Stack | Pass | Arm | Runs | Wall s | Main fold s | Fold thread waiting s | Fold submit s | Working set GB | Private GB | Render CPU % of a core | Others % of a core |')
print('| --- ' * 13 + '|')
for k, v in cells.items():
    print('| %s | %s | %s | %s | %d | %s | %s | %s | %s | %.1f | %.1f | %d | %d to %d |' % (*k, len(v), S([r['wall_s'] for r in v]), S([(folds(r) or [0])[-1] for r in v]),
          S([part(r, 'fold thread waiting') for r in v]), S([part(r, 'fold submit') for r in v]), max(r['peak_ws_gb'] for r in v), max(r['peak_private_gb'] for r in v),
          st.median(r['render_cpu_pct_of_a_core'] for r in v), min(r['others_cpu_pct_of_a_core'] for r in v), max(r['others_cpu_pct_of_a_core'] for r in v)))
print()
for f, s, c in dict.fromkeys(k[:3] for k in cells):
    for a, b in (('unset', 'c24'), ('rule', 'unset')):
        x, y = ({r['cell']: r for r in cells.get((f, s, c, z), [])} for z in (a, b))
        both = [z for z in x if z in y]
        if not both:
            continue
        d = [x[z]['wall_s'] - y[z]['wall_s'] for z in both]
        e = [(folds(x[z]) or [0])[-1] - (folds(y[z]) or [0])[-1] for z in both]
        m = st.median(y[z]['wall_s'] for z in both)
        print('%s %s %s: %s less %s: wall %+.2f s median (%s), %+.1f %%; main fold %+.2f s (%s)' % (f, s, c, a, b, st.median(d), ', '.join('%+.2f' % v for v in d), 100 * st.median(d) / m, st.median(e), ', '.join('%+.2f' % v for v in e)))
print('\nruns', len(R), 'clean', len(ok), 'not clean', bad, '; inputs unchanged', all(r['input_unchanged'] for r in R), '; lowest free GB', min(r['lowest_free_gb'] for r in R),
      '; owner idle s at the start, lowest', min(int(re.search(r'idle_s=([\d,]+)', r['probe']).group(1).replace(',', '')) for r in R), '; cpu_load before', sorted(int(re.search(r'cpu_load=(\d+)', r['probe']).group(1)) for r in R))
