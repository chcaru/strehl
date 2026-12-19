"""qf-review-apcompare: tables from the replay's output.

    python -I summ.py <out.jsonl> <jobs.jsonl> [<group> ...]

One line per job: choice, within_error, kept, control, and per compared aperture fine, tiles' error,
frames' error, tiles, focus shift. Then per group: how often each aperture was chosen, the range of
each aperture's reading, and the largest whole error.
"""
import collections
import json
import sys

rows = [json.loads(x) for x in open(sys.argv[1], encoding='utf-8')]
jobs = {j['name']: j for j in (json.loads(x) for x in open(sys.argv[2], encoding='utf-8'))}
want = set(sys.argv[3:])
groups = collections.OrderedDict()
for r in rows:
    j = jobs[r['name']]
    g = j.get('group', '?')
    if want and g not in want:
        continue
    groups.setdefault(g, []).append(r)
for g, rs in groups.items():
    print('==', g, len(rs), 'jobs')
    chosen = collections.Counter()
    reads = collections.defaultdict(list)
    errs = collections.defaultdict(list)
    for r in rs:
        if 'error' in r:
            print('  %-28s ERROR %s' % (r['name'], r['error']))
            continue
        c = r['check']
        chosen[c['choice']] += 1
        parts = []
        for a in c['compared']:
            f = a['f_number']
            tot = (a['fine_error'] ** 2 + a['fine_error_frames'] ** 2) ** 0.5
            if a['measured']:
                reads[f].append(a['fine'])
                errs[f].append(tot)
            parts.append('f%d %s %.3f +-%.3f/%.3f n%d dz%+.0f' % (
                f, 'M' if a['measured'] else '-', a['fine'], a['fine_error'], a['fine_error_frames'], a['tiles'],
                a['focus_shift']))
        nframes = ','.join(str(a['n']) for a in r['arms'])
        print('  %-28s ch %d in %s kept %s ctl %.3f%s fr[%s] | %s' % (
            r['name'], c['choice'], c['within_error'], 'Y' if c['kept_within_error'] else 'n',
            c['control']['fine'], '' if c['control']['passed'] else ' FAIL', nframes, '; '.join(parts)))
        print('  %28s %s' % ('', c['reason']))
    print('  chosen:', dict(chosen))
    for f in sorted(reads):
        v = reads[f]
        print('  f%d read %.3f .. %.3f (max/min %.3f), n %d, whole error up to %.3f' % (
            f, min(v), max(v), max(v) / min(v), len(v), max(errs[f])))
