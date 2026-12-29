"""green.py PICTURE COUNTED.json OUT.json : of what count.py found, only where the px is green: 8 steps of 255 or more over both red and blue."""
import collections, json, sys
import numpy as np, tifffile
try: a = tifffile.memmap(sys.argv[1], mode='r')
except ValueError: a = tifffile.imread(sys.argv[1])
j = json.load(open(sys.argv[2])); green = lambda x, y: (c := np.asarray(a[y, x]).astype(int) // 257)[1] - max(c[0], c[2]) >= 8
g = [b for b in j['bars'] if green(b['x'], b['y'])]; json.dump(g, open(sys.argv[3], 'w'))
print('bars', len(j['bars']), 'green', len(g), dict(collections.Counter(b['way'] for b in g)), 'longest', max(b['long'] for b in g), 'green dots', sum(green(x, y) for x, y, _ in j['dots']), 'of', len(j['dots']))
