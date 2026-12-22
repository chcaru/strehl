"""The table of places by peak, `rank` against the default, from compare.py's logs: python peaktable.py <title>=<log> ..."""
import re
import sys

print('| Subject | Peak, parts of the pin | Places | Nearer | Further | Median light, default to `rank` | Under 0.9, default to `rank` |')
print('| --- | --- | --- | --- | --- | --- | --- |')
for a in sys.argv[1:]:
    title, log = a.split('=', 1)
    t = open(log).read()
    t = re.search(r'== \S*rank against .*?(?=\n== |\Z)', t, re.S)[0]
    for m in re.finditer(r'(\d+\.\d) to\s+(\d+\.\d):\s+(\d+) places; nearer by over 3 %\s+(\d+), further\s+(\d+); light over the raws, median (\S+) -> (\S+), summed \S+ -> \S+; under 0.9 (\d+) -> (\d+)', t):
        lo, hi, n, near, far, d, r, ud, ur = m.groups()
        if int(n):
            band = 'over %g' % float(lo) if float(hi) > 900 else '%g to %g' % (float(lo), float(hi))
            print('| %s | %s | %s | %s | %s | %s to %s | %s to %s |' % (title, band, n, near, far, d, r, ud, ur))
            title = ''
