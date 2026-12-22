"""Review of qf-closeupp0: how often a lone bright event lands on the sensor, from the night's dark frames (lamp off).
python -I specks-darks.py <D folder> <out txt>
Every frame of a shutter time; events over T DN at sites that are quiet in the other frames of that time, sites within 6
of each other joined. Whole frames, so no glint and no choice of area."""
import json, pathlib, sys
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.stats import chi2
sys.path.insert(0, __file__.replace('\\', '/').rsplit('/', 1)[0])
import extract as X

def one(a):
    k, d, n = a
    return k, X.hits(X.decode(d, n), 30)

if __name__ == '__main__':
    by = {}
    for ev in sorted(pathlib.Path(sys.argv[1]).rglob('events.jsonl')):
        for x in open(ev, encoding='utf-8'):
            e = json.loads(x)
            if e['event'] == 'capture_buffered' and e['data']['exposure']['iso'] == 100:
                by.setdefault(e['data']['exposure']['shutter'], []).extend((str(ev.parent), f['name']) for f in e['data']['response']['files'])
    L = []
    for sh, fs in sorted(by.items(), key=lambda v: -len(v[1])):
        sec = (sh >> 16) / (sh & 0xffff)
        fs = [f for f in fs if (pathlib.Path(f[0]) / (f[1] + '.straw')).exists()][:32]
        if len(fs) < 8: continue
        with ProcessPoolExecutor(3) as ex:
            H = [h for _, h in sorted(ex.map(one, [(k, *f) for k, f in enumerate(fs)]), key=lambda v: v[0])]
        site = np.concatenate([h[:, 0].astype(np.int64) * 9504 + h[:, 1].astype(np.int64) for h in H]); fr = np.concatenate([np.full(len(h), k) for k, h in enumerate(H)]); A = np.concatenate(H)
        u, inv, cnt = np.unique(site, return_inverse=True, return_counts=True)
        q = cnt[inv] == 1; A, fr = A[q], fr[q]
        o = np.argsort(-A[:, 2]); ev = []
        for i in o:
            if not any(e[0] == fr[i] and abs(e[1] - A[i, 0]) < 7 and abs(e[2] - A[i, 1]) < 7 for e in ev): ev.append((fr[i], A[i, 0], A[i, 1], A[i, 2]))
        ev = np.array(ev) if ev else np.zeros((0, 4))
        for T in (60, 100, 200):
            n = int((ev[:, 3] >= T).sum()); lo = chi2.ppf(.025, 2 * n) / 2 if n else 0; hi = chi2.ppf(.975, 2 * n + 2) / 2
            L.append('%6.3f s, %d dark frames: events over %3d DN: %d; a frame %.2f [%.2f, %.2f]' % (sec, len(fs), T, n, n / len(fs), lo / len(fs), hi / len(fs)))
            print(L[-1], flush=True)
        L.append('        strongest: ' + ', '.join('%.0f' % v for v in ev[:8, 3])); print(L[-1])
    open(sys.argv[2], 'w', newline='\n').write('\n'.join(L) + '\n')
