"""Lane gate-windows: the fold traces of the timing run's renders, arm A against arm B, step by step.

  python trace-diff.py <timing out dir> <stack> <fold> [repeat ...]

Per fold pass (preview first, then the render), each step's seconds summed over its frames, the mean over the given
repeats (default 0 1 2), A, B and B - A; also the pass's fold seconds and the render's wall from timing.jsonl.
"""
import json
import pathlib
import re
import sys


def passes(log):
    out, cur = [], None
    for l in open(log, encoding='utf-8', errors='replace'):
        l = l.rstrip('\n')
        m = re.match(r'fold trace\s+: ([0-9.]+) s of fold', l)
        if m:
            cur = {'fold': float(m.group(1)), 'steps': {}}
            out.append(cur)
            continue
        m = re.match(r'\s{18}(.+?)\s+([0-9.]+) s over\s+(\d+)', l)
        if cur is not None and m:
            cur['steps'][m.group(1).strip()] = float(m.group(2))
        elif cur is not None and not l.startswith(' ' * 18):
            cur = None
    return out


def main(root, stack, fold, reps):
    root = pathlib.Path(root)
    walls = {}
    for line in open(root.parent / (sys.argv[5] if len(sys.argv) > 5 and sys.argv[5].endswith('.jsonl') else 'timing.jsonl'), encoding='utf-8'):
        r = json.loads(line)
        if r.get('stack') == stack and r.get('fold') == fold and not r.get('warm_up'):
            walls.setdefault(r['arm'], []).append(r['wall_s'])
    print('%s %s wall A %s B %s' % (stack, fold, walls.get('A'), walls.get('B')))
    arms = {}
    for arm in 'AB':
        ps = [passes(root / ('%s-%s-%s-%s' % (stack, fold, arm, n)) / 'log.txt') for n in reps]
        arms[arm] = ps
    npass = min(len(p) for a in arms.values() for p in a)
    for k in range(npass):
        print('pass %d' % k)
        fa = sum(p[k]['fold'] for p in arms['A']) / len(reps)
        fb = sum(p[k]['fold'] for p in arms['B']) / len(reps)
        print('  %-44s %7.2f %7.2f %+7.2f' % ('fold (s)', fa, fb, fb - fa))
        names = []
        for a in arms.values():
            for p in a:
                for n in p[k]['steps']:
                    if n not in names:
                        names.append(n)
        for n in names:
            va = sum(p[k]['steps'].get(n, 0.0) for p in arms['A']) / len(reps)
            vb = sum(p[k]['steps'].get(n, 0.0) for p in arms['B']) / len(reps)
            if va or vb:
                print('  %-44s %7.2f %7.2f %+7.2f' % (n, va, vb, vb - va))


if __name__ == '__main__':
    a = sys.argv[1:]
    main(a[0], a[1], a[2], a[3:] or ['0', '1', '2'])
