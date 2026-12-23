"""A thinned pass placed exactly as the full pass: python thinmap.py FULL-MAP.txt THIN-MAP.txt N OUT.txt

THIN-MAP is the map the thinned arm solved for itself; its header (name, digest, count, reference) stays. Its rows become rows 0, N, 2N ... of
FULL-MAP, so an arm that takes OUT differs from the full pass by its planes only, not by its alignment."""
import sys

full, thin, n, out = sys.argv[1:]
rows = {int(x.split()[0]): x.split(None, 1)[1] for x in open(full) if x[0].isdigit()}
o, k = [], 0
ref = {}
for name, p in (('full', full), ('thin', thin)):
    ref[name] = [int(x.split()[1]) for x in open(p) if x.startswith('reference ')][0]
assert ref['full'] == ref['thin'] * int(n), ref
for x in open(thin):
    if x[0].isdigit():
        i = int(x.split()[0])
        assert i == k
        x, k = '%d %s' % (i, rows[i * int(n)]), k + 1
    o.append(x)
open(out, 'w', newline='\n').write(''.join(o))
print(k, 'rows; reference', ref)
