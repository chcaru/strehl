"""One line a rule over all crops of tables/where-off-*.txt: greatest share off, crops over the synthesis' line, and verdicts by block that turn.   python -B sum-up.py"""
import re

T = {}
for f in ('seen', 'unseen'):
    for q in open('tables/where-off-%s.txt' % f, encoding='utf-8'):
        m = re.match(r'(\S+) +(\S+) +\| (16|front) +([\d.]+)% +([\d.]+)% +([\d.]+)% +([\d.]+)% +([\d.]+) .*\| (\d+) of (\d+) \((\d+) / (\d+)\)', q)
        if m:
            T.setdefault((m[2], m[3]), []).append((f, m[1], *map(float, m.groups()[3:])))
print('%-10s %-6s %9s %-8s %14s %10s | %s' % ('rule', 'kept', 'most off', 'where', 'crops over 0.5', 'over 1 DN', 'blocks with a verdict, of them turned by the kept planes'))
for (r, k), v in sorted(T.items(), key=lambda x: (x[0][1], max(q[2] for q in x[1]))):
    w = max(v, key=lambda q: q[2])
    a, b = sum(q[7] for q in v), sum(q[8] for q in v)
    print('%-10s %-6s %8.3f%% %-8s %8d of %d %9.1f%% | %5d, %4d (%.1f %%)' % (r, k, w[2], w[1], sum(q[2] > .5 for q in v), len(v), max(q[3] for q in v), b, a, 100 * a / max(b, 1)))
