"""qf-review-apcompare: markdown rows from the replay's output, by group and reference.

    python -I table.py <out.jsonl> <jobs.jsonl> [...pairs]
"""
import collections
import json
import sys

rows = collections.OrderedDict()
args = sys.argv[1:]
for outp, jobp in zip(args[0::2], args[1::2]):
    jobs = {j['name']: j for j in (json.loads(x) for x in open(jobp, encoding='utf-8'))}
    for line in open(outp, encoding='utf-8'):
        r = json.loads(line)
        j = jobs[r['name']]
        key = (j.get('group', '?'), j.get('ref', '-'))
        rows.setdefault(key, []).append(r)
print('| Group | Reference | Jobs | Chosen | f/5.6 (or the arm) fine | f/11 fine | Whole error, max | Tiles |')
print('| --- | --- | --- | --- | --- | --- | --- | --- |')
for (g, ref), rs in rows.items():
    ch = collections.Counter()
    v = collections.defaultdict(list)
    err, tiles = 0.0, []
    for r in rs:
        c = r['check']
        ch[c['choice']] += 1
        for a in c['compared']:
            if a['measured']:
                k = 'f11' if a['f_number'] == 1100 else 'arm' if a['f_number'] != 1100 else ''
                v[k if k == 'f11' else 'a%d' % a['f_number']].append(a['fine'])
                err = max(err, (a['fine_error'] ** 2 + a['fine_error_frames'] ** 2) ** 0.5)
            tiles.append(a['tiles'])
    arms = '; '.join('f/%g %.3f to %.3f' % (int(k[1:]) / 100, min(x), max(x)) for k, x in sorted(v.items())
                     if k != 'f11')
    f11 = '%.3f to %.3f' % (min(v['f11']), max(v['f11'])) if v.get('f11') else '-'
    chosen = ', '.join('f/%g x%d' % (f / 100, n) for f, n in sorted(ch.items()))
    print('| %s | %s | %d | %s | %s | %s | %.3f | %d to %d |' % (g, ref, len(rs), chosen, arms or '-', f11, err,
                                                               min(tiles), max(tiles)))
