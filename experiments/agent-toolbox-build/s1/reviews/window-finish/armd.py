"""Point C, second half: how far the restoration's own measurement moves when the merge changes as an arm changes it. Each arm is
measured on the window alone (cutoffs given from the whole render's log); the change against today's is then put onto the whole
picture's kernels, and the finished crop compared. armd.py scarab"""
import sys; from w import *
name = 'scarab'; CUT = '0.685,0.768,0.884'; rec = json.loads(REC(name).read_text())
HAZE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
ARMS = {'today': (WIN['scarab'], {}), 'haze': (WIN['scarab'], HAZE), 'cure': (WIN['scarab'], CURE), 'join': (WIN['mended'], {})}
K = lambda r: [np.array(k['taps'], np.float64).reshape(2*k['radius']+1, -1) for k in r['restoration']['Kernels']]
al, light = {}, {}
for a, (d, sets) in ARMS.items():
    x, m, told = finish(d, f'alone-{a}', {**sets, 'STREHL_OPTICAL_RESTORE_CUTOFF': CUT}, REC(name), extra=('--alone',), check=False)
    if x is None: print(a, 'refused:', told.stderr[-600:]); continue
    al[a] = json.loads((G/'out'/f'alone-{a}/finish.json').read_text()); light[a] = m
    print(a, 'measured alone: radii', [k['radius'] for k in al[a]['restoration']['Kernels']], 'subject', al[a]['subject'], flush=True)
    log = (G/'out'/f'alone-{a}/log.txt').read_text(encoding='utf8'); import re; print('   ', re.findall(r'delivers [0-9.]+', log), re.findall(r'0\.41\)', log)[:1], re.findall(r'target [0-9.]+ px chosen', log), re.findall(r'\d+ tiles[^;]{0,60}', log)[:2])
def fit(k, r):
    m = len(k)//2; return np.pad(k, r-m) if m < r else k[m-r:m+r+1, m-r:m+r+1]
base = K(rec); t = K(al['today'])
def dnx(a, b): return dn(a, b, 256)
for a in al:
    if a == 'today': continue
    q = K(al[a]); new = []; ch = []
    for c in range(3):
        r = max(len(base[c]), len(q[c]), len(t[c]))//2; dk = fit(q[c], r)-fit(t[c], r); ch.append((round(float(np.abs(dk).max()), 5), round(float(np.abs(dk).sum()), 5))); new.append(fit(base[c], r)+dk)
    lev = rec['subject']*al[a]['subject']/al['today']['subject']
    f = G/'out'/f'moved-{a}.json'; f.write_text(json.dumps(rec | {'subject': lev, 'restoration': {'Kernels': [dict(radius=len(k)//2, taps=[float(np.float32(v)) for v in k.ravel()]) for k in new]}}))
    d = ARMS[a][0]; after = RING if a == 'cure' else {}
    x, _, _ = finish(d, 'mv', {}, REC(name), light=light[a]); y, _, _ = finish(d, 'mv', {}, f, light=light[a])
    print(a, 'kernel moved by (greatest tap, sum of taps) R G B', ch, 'level', round(lev, 2), '-> the finished place moves by', dnx(x, y), flush=True)
    z, _, _ = finish(WIN['scarab'], 'mv', {}, REC(name), light=light['today']); print('    the arm itself moves it by', dnx(x, z))
    if after:
        x, _, _ = finish(d, 'mv', after, REC(name), light=light[a]); y, _, _ = finish(d, 'mv', after, f, light=light[a]); print('    with ring and radius 8', dnx(x, y))
    X, Y = corner(d)
    for (px, py) in [(3960,4561),(4137,4517),(3889,5698),(4143,4786),(4240,4515),(4266,4286),(4263,5029),(4100,4904),(4595,4212),(3835,5157)]:
        j, i = py-Y, px-X; s = np.s_[max(j-12, 0):j+13, i-12:i+13]; g = lambda v: float(up(v)[s][..., 1].sum()); print('      ', (px, py), 'green within 12 px changes by', f'{g(y)/g(x)-1:+.5f}', end='')
    print()
