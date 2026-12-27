import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
# places.py: how far let and take differ in the finished picture at each of the 30 places asked about
import re, numpy as np, tifffile
P = [tuple(map(int, t)) for t in re.findall(r'^   outline (\d+),(\d+) :', open('b.log', encoding='utf-8').read(), re.M)]
a = tifffile.imread('out/wave/again.tif'); b = tifffile.imread('out/take/again.tif'); n = 0
for x, y in P:
    s = np.s_[y-181-40:y-181+40, x+44-40:x+44+40]; d = np.abs(a[s].astype(int) - b[s]).max(-1) / 257; v = np.maximum(a[s], b[s]).max(-1) / 257
    print(x, y, 'most %.1f of 255' % d.max(), 'px over 3: %d' % (d > 3).sum()); n += d.max() > 8
print('over 8 of 255:', n, 'of', len(P))
