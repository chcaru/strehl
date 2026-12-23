"""Reads the ledger and the logs of the final package's runs and prints the record's table rows with the expected value beside each."""
import pathlib
import re

S = pathlib.Path('C:/strehl-scratch/impl/qf-c25')
want = {}
for b in ('p1', 'p2', 'p3'):
    for x in (S / 'batch' / (b + '.txt')).read_text().splitlines():
        m = re.match(r'stack (\S+) .*#\s*(.*)$', x)
        if m:
            want[m[1]] = m[2]
for x in (S / 'ledger.txt').read_text(encoding='utf-8').splitlines():
    m = re.match(r'(\S+ \S+) (\S+) stack exe pkg (\w+) cache (\S+) set (\{.*?\}) exit (\d+)\s+(.*?)\s*master (\S+) input unchanged (\w+) low ([\d.]+)', x)
    if not m or m[2] not in want:
        continue
    log = (S / 'runs' / m[2] / 'render.log').read_text(encoding='utf-8', errors='replace')
    build = re.search(r'\((desktop-\w+)\)', log)
    a, b = (re.search(k + r'.*?(\d\d:\d\d:\d\d)', log) for k in (r'\nstart ', r' end '))
    sec = lambda v: sum(int(q) * f for q, f in zip(v.split(':'), (3600, 60, 1)))      # noqa: E731
    wall = sec(b[1]) - sec(a[1]) if a and b else None
    w = want[m[2]]
    verdict = 'EQUAL' if m[8][:16] == w[:16] else ('NOT EQUAL' if re.match(r'[0-9a-f]{16}$', w) else w)
    print('%-28s %-16s %-9s exit %s %3s s low %s GB in.unch. %s %s %s %s' % (m[2], m[8][:16], verdict, m[6], wall, m[10], m[9], m[4], m[5], (build[1] if build else '')))
