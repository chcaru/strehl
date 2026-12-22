"""Review of qf-lightwarn: the reading on the owner's stacks, by capture and by how far the lens moved.

    python -I steady.py <dump dir> [<all-members dump dir>]

Per stack of 24 planes or more: the commonest lens step, the neighbour steps (90th, 99th percentile, largest), the
largest step among planes whose own four shots agree within 0.5 % on both sides (the lamp shown quiet there, from the
all-members dump: what is left is the focus and a change between the groups), and the colour (largest | red - green |
and | blue - green | of a neighbour step). Then every link of the stacks that do not warn, pooled by lens distance.
"""
import json
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).parent))
import sums as S  # noqa: E402


def main():
    d, d4 = sys.argv[1], sys.argv[2] if len(sys.argv) > 2 else None
    pool, steps, caps = {}, [], 0
    for x in open(d + '/summary.jsonl'):
        v = json.loads(x)
        key = v['key']
        reads = [json.loads(y) for y in open('%s/%s.reading.jsonl' % (d, key))]
        planes = {r['plane'] for r in reads}
        if len(planes) < 24:
            continue
        where = {}
        for y in open('%s/%s.jsonl' % (d, key)):
            w = json.loads(y)
            if w['used'] and w['member'] == 1 and w['tier'] == 'base':
                where[w['plane']] = w['target']
        near, colour, links = [], [], []
        last = {r['plane']: r for r in reads}
        for p, r in last.items():
            for l in r['light']['links']:
                if l[0] not in last or last[l[0]]['group_id'] != l[1]:
                    continue
                links.append((abs(p - l[0]), abs(where[p] - where[l[0]]) if where.get(p) is not None else None,
                              abs(l[2])))
                if abs(p - l[0]) == 1:
                    near.append((min(p, l[0]), abs(l[2])))
                    s = l[3]
                    if None not in s:
                        colour.append(max(abs(s[0] - (s[1] + s[2]) / 2), abs(s[3] - (s[1] + s[2]) / 2)))
        quiet = None
        if d4 and pathlib.Path('%s/%s-all.f32' % (d4, key)).exists():
            try:
                lines, a = S.load('%s/%s-all' % (d4, key))
            except ValueError:
                lines = []
            sp = {}
            for i, w in enumerate(lines):
                if w['tier'] == 'base' and w['used']:
                    sp.setdefault(w['plane'], {})[w['member']] = i
            ok = set()
            for p, m in sp.items():
                if len(m) == 4:
                    t = [S.step(a[m[1]], a[m[k]]) for k in (2, 3, 4)]
                    if all(t) and max(abs(z[0]) for z in t) < 0.005:
                        ok.add(p)
            q = [s for p, s in near if p in ok and p + 1 in ok]
            if q:
                quiet = (len(q), 100 * np.quantile(q, .99), 100 * max(q))
        n = np.array([s for _, s in near])
        t = np.array([w for k, w, _ in links if k == 1 and w is not None])
        print('%-28s planes %3d  lens step %5s  steps 90th %.2f 99th %.2f largest %.2f %%  %s  colour largest %.2f %%%s'
              % (key[6:], len(planes), '%.0f' % np.median(t) if len(t) else '?', *(100 * np.quantile(n, [.9, .99, 1])),
                 'quiet shots both sides: %3d steps, 99th %.2f largest %.2f %%' % quiet if quiet else ' ' * 55,
                 100 * max(colour, default=float("nan")), '  WARNS' if v['words'] else ''))
        if not v['words']:
            caps += 1
            steps += list(n)
            for k, w, s in links:
                if w is not None:
                    pool.setdefault(k, []).append((w, s))
    steps = np.array(steps)
    print('\n%d stacks that do not warn, %d neighbour steps: 99th %.2f, 99.9th %.2f, largest %.2f %%; over 3 %%: %d'
          % (caps, len(steps), *(100 * np.quantile(steps, [.99, .999, 1])), (steps > 0.03).sum()))
    for k in sorted(pool):
        w, s = np.array(pool[k]).T
        print('links of %2d planes: %5d, lens moved %4.0f to %4.0f (median %4.0f); 90th %.2f 99th %.2f largest %.2f %%' % (
            k, len(s), w.min(), w.max(), np.median(w), *(100 * np.quantile(s, [.9, .99, 1]))))


if __name__ == '__main__':
    main()
