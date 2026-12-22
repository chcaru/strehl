"""Review of qf-closeupp0: a number that would have shown the knock. For every solve still on disk: the largest disagreement of
the two maps from one plane to the next (rms over the frame, plane px), its median, and what the stop rule reads.
python -I stepgap.py <report folder> ..."""
import json, pathlib, sys
import numpy as np
G = np.array([x + 1j * y for x in np.linspace(-2376, 2376, 17) for y in np.linspace(-1584, 1584, 11)])
for p in sys.argv[1:]:
    R = np.genfromtxt(p + '/infocus-tracks.csv', delimiter=',', names=True); j = json.load(open(p + '/infocus-outcome.json'))
    f = lambda c: ((1 + R[c + 'g'] + 1j * R[c + 'rot'])[:, None] * G + (R[c + 'tx'] + 1j * R[c + 'ty'])[:, None])
    def rel(c):     # move of the picture from plane k to k+1, at the frame's points
        a = 1 + R[c + 'g'] + 1j * R[c + 'rot']; b = R[c + 'tx'] + 1j * R[c + 'ty']; q = a[1:] / a[:-1]
        return q[:, None] * G + (b[1:] - q * b[:-1])[:, None]
    d = np.sqrt((abs(rel('') - rel('ladder_')) ** 2).mean(1)); k = np.argsort(-d)[:3]
    print('%-70s planes %3d  chose in-focus %-5s  step gap median %.2f, largest %s | tiles kept %d of %d' % ('/'.join(pathlib.Path(p).parts[-5:-1]), len(R), j['chose_infocus'], np.median(d), ', '.join('%.2f at %d' % (d[i], i) for i in k), j['kept'], j['tiles']))
