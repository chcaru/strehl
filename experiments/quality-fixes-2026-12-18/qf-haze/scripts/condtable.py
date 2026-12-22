"""One line an arm from conditions.py's JSON:  python condtable.py <json> [...]"""
import json
import sys

print('%-14s %-11s %-19s %-11s %-17s %-6s %-5s %-5s %-19s %-14s' % ('arm', 'P1 r0/r1', 'P2 med 99.9 ring', 'bright', 'black r0/r1/r2', 'clean', 'held', 'smth', 'held nearer (n)', 'passes'))
for p in sys.argv[1:]:
    for n, o in json.load(open(p)).items():
        f = lambda k, w='%.2f': '/'.join(w % v for v in o[k])  # noqa: E731
        print('%-14s %-11s %-19s %-11s %-17s %-6.2f %-5.3f %-5.2f %-19s %s' % (n, f('P1'), f('P2', '%.3f'), '%.2f/%.2f' % tuple(o['P4 bright'][:2]), f('P4 black', '%d'), max(o['P5 clean three']),
              o['P5 held'][-1], o['P5 smooth'][-1], '%.2f (%d)' % (o['nearer captured, held'][1], o['nearer captured, held'][0]), ' '.join(k for k, v in o['pass'].items() if v)))
