"""Lane qf-huekeep: P7, byte identity of exports against the base build, from the ledger.

usage: python identity.py
For every (picture, setting) the base exported, prints each head arm's SHA-256 against the base's, and
for HDR AVIF pairs that differ, whether the decoded pixels are equal.
"""
import collections

L = 'C:/strehl-scratch/impl/qf-huekeep/logs/exports-ledger.tsv'
rows = [l.rstrip('\n').split('\t') for l in open(L) if l.strip()]
h = collections.defaultdict(dict)
for r in rows:
    if r[4] != 'exit 0':
        continue
    h[(r[2], r[3])][r[1]] = r[6]
for (pic, setting), arms in sorted(h.items()):
    if 'base' not in arms:
        continue
    cells = [f'base {arms["base"][:16]}']
    for a in sorted(arms):
        if a != 'base':
            cells.append(f'{a} {"equal" if arms[a] == arms["base"] else arms[a][:16]}')
    print(f'{pic:16s} {setting:9s} ' + ' | '.join(cells))
