"""Raw windows of any stack, and their gather on the picture's grid (rawcut.py and rawpic.py made general).
    python raws2.py <run folder> <warp map> <capture> <out.npz> <name>:<x>:<y>:<plane lo>:<plane hi> [...]     (under the lock)
Windows of 280 px round picture point (x, y), for the planes in the range that have both exposures; the capture is only read."""
import json, pathlib, re, struct, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor
import numpy as np
W = pathlib.Path('C:/strehl-scratch/impl/qf-glintsquares/flakes'); SW, SH, N = 9504, 6336, 280
def placements(path):
    f = lambda h: struct.unpack('>d', bytes.fromhex(h))[0]
    return {int(m[1]): tuple(f(m[i]) for i in range(2, 6)) for m in (re.match(r'(\d+) placed (\w{16}) (\w{16}) (\w{16}) (\w{16})', s) for s in open(path, encoding='utf-8')) if m}
def to_sensor(x, y, w, K):
    ar, ai, bx, by = w; x, y = (x + .5 - SW / 2) * K, (y + .5 - SH / 2) * K
    return ar * x - ai * y + 2 * bx + SW / 2 - .5, ai * x + ar * y + 2 * by + SH / 2 - .5
def raw(p):
    import rawpy
    p = pathlib.Path(p)
    if p.exists():
        with rawpy.imread(str(p)) as r: return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.int32).copy() - 512
    with tempfile.TemporaryDirectory(dir=W) as t:
        subprocess.run([str(W / 'strehl-raw-archive.exe'), 'restore', str(p) + '.straw', '--output-dir', t], check=True, capture_output=True)
        with rawpy.imread(str(pathlib.Path(t) / p.name)) as r: return r.raw_image[20:20 + SH, 32:32 + SW].astype(np.int32).copy() - 512
class Raws:
    """tier 'base' or 'short'; values in camera colours over the pin, the short exposure times `ratio`."""
    def __init__(s, f): s.D = {k: v for k, v in np.load(f).items()}; s.P = s.D['planes']
    def planes(s, n): return s.D[n + '-planes']
    def ratio(s): return float(s.D['ratio'])
    def gather(s, n, tier, plane, x0, y0, w, h, sig=.45, dx=0., dy=0.):
        i = list(s.planes(n)).index(plane); q = s.D[f'{n}-{tier}'][i].astype(float); cx, cy = s.D[n + '-corner'][i]; k0 = list(s.P).index(plane)
        xx, yy = np.meshgrid(np.arange(x0, x0 + w) + dx, np.arange(y0, y0 + h) + dy)
        a, b = to_sensor(xx, yy, s.D['placements'][k0], float(s.D['K'])); a -= cx; b -= cy; num = np.zeros((h, w, 3)); den = num.copy(); top = np.zeros((h, w))
        for m, (px, py) in enumerate(s.D['positions'][k0]):
            u, v = a + px, b + py; ui, vi = np.rint(u).astype(int), np.rint(v).astype(int)
            for ddy in (-1, 0, 1):
                for ddx in (-1, 0, 1):
                    X = np.clip(ui + ddx, 0, N - 1); Y = np.clip(vi + ddy, 0, N - 1); c = (X % 2) + (Y % 2); k = np.exp(-((X - u) ** 2 + (Y - v) ** 2) / (2 * sig * sig)); val = q[m, Y, X]; top = np.maximum(top, val)
                    for z in range(3): num[..., z] += k * val * (c == z); den[..., z] += k * (c == z)
        return num / np.maximum(den, 1e-9) / 15872 * (s.ratio() if tier == 'short' else 1), top / 15872
if __name__ == '__main__':
    run, mp, cap, out = sys.argv[1:5]; run, cap = pathlib.Path(run), pathlib.Path(cap); w = placements(mp); K = json.load(open(run / 'result.depth.json'))['cover']['k']
    G = {q['frame']: q for q in json.load(open(run / 'result.four-shot-groups.json'))['groups']}
    g = {}
    for s in open(cap / 'events.jsonl', encoding='utf-8'):
        e = json.loads(s)
        if e['event'] == 'capture_buffered': g.setdefault(e['data']['ordinal'], {})['short' if (e['data'].get('tier') or 'base') != 'base' else 'base'] = [x['name'] for x in e['data']['response']['files']]
    log = (run / 'render.log').read_text(errors='replace'); r = [float(v) for v in re.findall(r'ratio ([\d.]+)-([\d.]+)', log)[-1]]
    places = [(n, int(x), int(y), int(a), int(b)) for n, x, y, a, b in (q.split(':') for q in sys.argv[5:])]
    planes = [o for o in sorted(g) if len(g[o]) == 2 and o in w and any(a <= o <= b for *_, a, b in places)]
    D = dict(planes=np.array(planes), placements=np.array([w[o] for o in planes]), K=K, ratio=sum(r) / 2,
             positions=np.array([[(0., 0.)] + ([tuple(m['position']) for m in G[o]['members']] if o in G and len(G[o]['members']) == 3 else [(np.nan, np.nan)] * 3) for o in planes]))
    def one(o):
        A = {t: [raw(cap / f) for f in g[o][t]] for t in ('base', 'short')}; R = {}
        for n, x, y, a, b in places:
            if a <= o <= b:
                cx, cy = (int(v - N / 2) & ~1 for v in to_sensor(x, y, w[o], K))
                R[n] = (cx, cy), *(np.stack([q[cy:cy + N, cx:cx + N] for q in A[t]]).astype(np.int16) for t in ('base', 'short'))
        print('plane', o, flush=True); return R
    with ThreadPoolExecutor(5) as ex: R = list(ex.map(one, planes))
    for n, *_ in places:
        q = [(o, x[n]) for o, x in zip(planes, R) if n in x]
        D[n + '-planes'] = np.array([o for o, _ in q]); D[n + '-corner'] = np.array([x[0] for _, x in q]); D[n + '-base'] = np.stack([x[1] for _, x in q]); D[n + '-short'] = np.stack([x[2] for _, x in q])
    np.savez(out, **D); print('done', planes, 'K', K, 'ratio', r)
