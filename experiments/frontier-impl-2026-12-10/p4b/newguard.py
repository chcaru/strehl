"""Lane p4b, the guard: groups assembled exactly under the new guard, against the renders before it.

  python newguard.py <out dir> <results2/records dir>
"""
import json
import pathlib
import sys

PAIRS = [('prod', 'prod-exact'), ('D', 'D-exact'), ('B5', 'B5-exact'), ('B6', 'B6-exact'), ('B7', 'B7-exact'),
         ('dense1', 'dense1796900092655-exact'), ('dense2', 'dense1796900324430-exact'),
         ('dense3', 'dense1796900554801-exact'), ('dense4', 'dense1796900787786-exact')]


def groups(p):
    return {g['frame']: g for g in json.load(open(p))['groups']}


def main(out, rec):
    out, rec = pathlib.Path(out), pathlib.Path(rec)
    tot = [0, 0]
    for n, old in PAIRS:
        new = groups(out / ('g-' + n) / 'result.four-shot-groups.json')
        before = groups(rec / (old + '.four-shot-groups.json'))
        used = sum(bool((g.get('exact') or {}).get('used')) for g in new.values())
        was = sum(bool((g.get('exact') or {}).get('used')) for g in before.values())
        tot[0] += used
        tot[1] += len(new)
        print('%-7s %3d of %3d assembled exactly (before the new guard %d)' % (n, used, len(new), was))
        for f, g in sorted(new.items()):
            e, b = g.get('exact') or {}, (before.get(f) or {}).get('exact') or {}
            if b.get('used') and not e.get('used'):
                print('    newly falls back: frame %d plane %s: %s; guard %s' % (f, g.get('plane'), e.get('fallback'),
                                                                               e.get('guard')))
            elif e.get('used') != b.get('used'):
                print('    changed: frame %d: before %s, now %s (%s)' % (f, b.get('used'), e.get('used'),
                                                                     e.get('fallback')))
    print('all: %d of %d' % tuple(tot))


if __name__ == '__main__':
    main(*sys.argv[1:3])
