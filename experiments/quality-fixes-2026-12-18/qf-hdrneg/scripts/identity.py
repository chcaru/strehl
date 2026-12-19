"""Lane qf-hdrneg: compare the exports' SHA-256 across arms from exports/ledger.tsv (last line per key)."""
import collections

rows = {}
for line in open(r'C:\strehl-scratch\impl\qf-hdrneg\exports\ledger.tsv'):
    f = line.rstrip('\n').split('\t')
    if len(f) < 7 or f[4] != 'exit 0':
        continue
    rows[(f[1], f[2], f[3])] = f[6]
by = collections.defaultdict(dict)
for (arm, subject, s), digest in rows.items():
    by[(subject, s)][arm] = digest
print('subject\tsettings\tarms\tagainst base')
for (subject, s), arms in sorted(by.items()):
    base = arms.get('base')
    verdict = []
    for arm in ('unset', 'pass', 'odd'):
        if arm in arms:
            verdict.append(f'{arm} {"EQUAL" if arms[arm] == base else "differs"}')
    print(f'{subject}\t{s}\tbase {base[:16] if base else "-"}\t' + '; '.join(verdict))
