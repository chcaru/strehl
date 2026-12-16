"""Review step-pair: from the lane's pair-*.json, the detail transfer divided by the far-tile transfer.

    python -I ratio.py <lane results dir>

A shift-invariant filter (a restoration of another strength, a planted Gaussian) scales the detail tiles and the
far tiles (subject focused past the band's far end, the same last plane in every arm) alike, so the ratio cancels
it; a step loss lowers only in-focus tiles. Caveat: the lane's 'beyond' class is focus over END - 48, so it holds
some tiles inside the band's last 48 units.
"""
import json
import pathlib
import sys

d = pathlib.Path(sys.argv[1])
print('%-22s %8s %8s %8s %8s %8s %8s' % ('pair', 'T2det', 'T2far', 'ratio', 'T3det', 'T3far', 'ratio3'))
for p in sorted(d.glob('pair-*.json')):
    if 'web' in p.name:
        continue
    r = json.loads(p.read_text())
    a, b = r['detail']['TB2']['median'], r['beyond']['TB2']['median']
    a3, b3 = r['detail']['TB3']['median'], r['beyond']['TB3']['median']
    print('%-22s %8.4f %8.4f %8.4f %8.4f %8.4f %8.4f' % (p.stem[5:], a, b, a / b, a3, b3, a3 / b3))
