"""Four readings that the table of timings.py does not make, by limits set in the review before any figure was seen.
  python extra-limits.py <folder of the timing run>/samples.jsonl
  python extra-limits.py --check      made-up samples: as they should be, then each arm made worse
Exit 1 when one is a regression, 2 when an arm is missing."""
import json, statistics, sys
def read(rows):
    v = {}
    for r in rows:
        if 'probe' in r or not r.get('counted'): continue
        v.setdefault((r['timing'], r['arm']), []).append(r['seconds'])
        if r['arm'] == 'switch': v.setdefault((3, 'switch to ' + r['step']), []).append(r['seconds'])
    m = {k: statistics.median(x) for k, x in v.items()}; out = []
    def limit(words, x, y, factor, plus):
        if x not in m or y not in m: out.append((words, None)); return
        out.append(('%s: %.3f s against %.3f s (%d and %d samples)' % (words, m[x], m[y], len(v[x]), len(v[y])), m[x] > m[y] * factor and m[x] > m[y] + plus))
    for c in ('key', 'keep', 'black'): limit('3, a switch to %s over an exposure change by more than 25 %% and 0.1 s' % c, (3, 'switch to ' + c), (3, 'edit-off'), 1.25, .1)
    limit('2, a moved corner with Keep over one without by more than 25 % and 0.1 s: it builds no map', (2, 'corner-keep'), (2, 'corner-key'), 1.25, .1)
    limit('2, a finished lasso over a moved corner with Keep by more than 25 % and 0.1 s', (2, 'lasso'), (2, 'corner-keep'), 1.25, .1)
    limit('9, the marks with Keep over those without by more than twice and 0.1 s: one more picture, no map', (9, 'clip-keep'), (9, 'clip-none'), 2, .1)
    return out
def check():
    base = [dict(timing=t, arm=a, step=s, seconds=x, counted=True) for t, a, s, x in ((3, 'edit-off', 'low', .5), (3, 'switch', 'key', .5), (3, 'switch', 'keep', .5), (3, 'switch', 'black', .5), (2, 'corner-key', 'x', 1.), (2, 'corner-keep', 'x', 1.1), (2, 'lasso', 'x', 1.1), (9, 'clip-none', 'x', .5), (9, 'clip-keep', 'x', .9)) for _ in range(4)]
    good = [b for _, b in read(base)] == [False] * 6
    for i, (arm, step) in enumerate((('switch', 'key'), ('switch', 'keep'), ('switch', 'black'), ('corner-keep', 'x'), ('lasso', 'x'), ('clip-keep', 'x'))):
        hit = [b for _, b in read([dict(r, seconds=r['seconds'] + 1) if (r['arm'], r['step']) == (arm, step) else r for r in base])]; ok = hit[i] is True and sum(map(bool, hit)) == 1
        print(arm, step, 'one second more: caught' if ok else 'WRONG'); good = good and ok
    return good and read(base[4:])[0][1] is None
if __name__ == '__main__':
    if sys.argv[1:] == ['--check']: fine = check(); print('all as it says:', fine); raise SystemExit(0 if fine else 1)
    if len(sys.argv) != 2: raise SystemExit(__doc__)
    out = read([json.loads(l) for l in open(sys.argv[1], encoding='utf-8') if l.strip()])
    for w, bad in out: print({True: 'REGRESSION  ', False: 'within      ', None: 'NOT JUDGED  '}[bad] + w)
    raise SystemExit(1 if any(b for _, b in out) else 2 if any(b is None for _, b in out) else 0)
