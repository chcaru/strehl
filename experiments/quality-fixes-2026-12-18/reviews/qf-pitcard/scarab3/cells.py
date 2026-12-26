"""Rule 1c: extent.py and cost.py as they were, on the three windows, with the whole masters' light.   python -B cells.py <window>"""
from lib3 import *
k = sys.argv[1]; f = WIN[k]; names = {'today': 'C', 'K2': 'K2', 'K3': 'K3'}; x0, y0, WW, HH = frame(f)
def arm(n, a): return np.ascontiguousarray(master(names[a])[y0 + OFF:y0 + HH - OFF, x0 + OFF:x0 + WW - OFF], 'f4') @ BACK
lib.arm, lib.OUT = arm, O; (O / f).mkdir(exist_ok=True); E = (ME / 'extent.py').read_text('utf-8').split('\n'); E = [l for l in E if not l.startswith(('low = ', 'l = R & (kt < .5); print('))]
S = '\n'.join(E).replace("('haze', 'haze from 1', 'pits', 'per level')", "('K2', 'K3')"); sys.argv = ['extent.py', f]; G = {'__name__': 'x'}; exec(compile(S, 'extent.py', 'exec'), G)
z = np.load(O / f / 'extent.npz'); R = z['real'] & z['inside']; lost = R & (z['today'] < .5)
for a in ('K2', 'K3'): ok = (z[a] >= .8) & (z[a + '_alike'] >= .8); print('  LOST %s: real %d, lost in C %d, back in %s %d, newly lost %d at %s' % (k, R.sum(), lost.sum(), a, (lost & ok).sum(), (R & (z['today'] >= .5) & (z[a] < .5)).sum(), list(zip(z['x'][R & (z['today'] >= .5) & (z[a] < .5)].tolist(), z['y'][R & (z['today'] >= .5) & (z[a] < .5)].tolist()))), flush=True)
print('  still lost in K3', int((R & (z['K3'] < .5)).sum())); del G
S = (ME / 'cost.py').read_text('utf-8').replace("('today', 'haze', 'haze from 1', 'pits', *sys.argv[2:], 'must fail')", "('today', 'K2', 'K3', 'must fail')"); sys.argv = ['cost.py', f]; exec(compile(S, 'cost.py', 'exec'), {'__name__': 'x'})
c = np.load(O / f / 'cost.npz'); s = z['strong'] & z['inside']
for a, b in (('K2', 'today'), ('K3', 'today'), ('K3', 'K2')):
    for q, w in (('o', 'light'), ('d', 'dark')): m = s & (c[a + '_' + q] > .15) & (c[b + '_' + q] <= .15); u = s & (c[a + '_' + q] <= .15) & (c[b + '_' + q] > .15); print('  too %s, %s against %s: new %d, gone %d; new at %s' % (w, a, b, m.sum(), u.sum(), list(zip(z['x'][m].tolist(), z['y'][m].tolist()))[:12]))
