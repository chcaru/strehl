"""Where does one sensor place land in the picture, plane by plane, and does a listed hot site ever land on the two specks?"""
import json, re, struct, numpy as np      # noqa: E401
M = json.load(open('C:/strehl-scratch/impl/qf-c27b/places.json'))['green-scarab-map']      # a path that names a capture stays out of the repository
f = lambda h: struct.unpack('>d', bytes.fromhex(h.replace('0x', '')))[0]      # noqa: E731
P = []
for l in open(M):
    h = re.findall(r'\b(?:0x)?([0-9a-f]{16})\b', l)
    if len(h) >= 4 and not l.startswith(('stack', '#')): P.append([f(x) for x in h[:4]])      # noqa: E701
P = np.array(P); a, b = P[:, 0] + 1j * P[:, 1], P[:, 2] + 1j * P[:, 3]      # noqa: E702
print('placements', len(P), 'scale', abs(a).min().round(4), abs(a).max().round(4), 'shift px of a plane', abs(b).max().round(2))
c = 9504 / 2 - .5 + 1j * (6336 / 2 - .5)      # frame = a * reference + b, in plane px (two sensor px) about the centre
COV = 0.9905      # the log's 'field of view scaled to'
into = lambda z: 2 * (a * ((z - c) * COV / 2) + b) + c      # picture -> sensor, each plane      # noqa: E731
out = lambda z: 2 * (((z - c) / 2 - b) / a) / COV + c      # sensor -> picture      # noqa: E731
sites = np.array([[float(v) for v in l.split()[:3]] for l in open('G:/strehl-work/qf-c27/masters/green-scarab/ring-floor-hot-sites/result.tiff.hot-sites.txt').read().split('\n')[2:] if l])
for n, z in (('blue', 8744 + 5203j), ('green', 3749 + 4704j)):
    s = into(z); print(n, 'speck: the sensor places behind it run over', round(float(np.ptp(s.real))), 'by', round(float(np.ptp(s.imag))), 'px')      # noqa: E702
    t = out(s[len(s) // 2]); print('   one sensor place there runs over', round(float(np.ptp(t.real))), 'by', round(float(np.ptp(t.imag))), 'px of the picture')      # noqa: E702
    d = [abs(out(x + 1j * y) - z).min() for x, y, _ in sites]; i = int(np.argmin(d)); print('   nearest any listed site ever comes: %.0f px (site %d, %d)' % (d[i], *sites[i, :2]))      # noqa: E702
