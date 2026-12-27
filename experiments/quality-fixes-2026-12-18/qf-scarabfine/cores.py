"""The glints themselves, px over 4 times the body: python -B cores.py <window> <arm files> ...
Detail under 2 px on those px only, steady light. `kept`: as strongly as the two sharp shots share it. `foreign`: the arm's power there that goes
with neither shot, over the shared power; one shot against its neighbour gives what a single shot itself has too much."""
from common import *
from skin import left_in

name = sys.argv[1]; w = window(name); c = Cells(w); bend = J._steady(w); s = shots(name); _, over = left_in(name); a, b = np.array(s['a']), np.array(s['b'])
fine = lambda v: v - blur(v, 1.6)
on = (over[c.on] > 0) & c.spread(s['real'] & c.inside); A, B = fine(a)[c.on][on].astype(float), fine(b)[c.on][on].astype(float); both = (A * B).mean()
print(f'## {name}: {on.sum()} px of glint; shared {both:.0f} noises^2')
for f in ['one shot'] + sys.argv[2:]:
    P = A if f == 'one shot' else fine(np.nan_to_num(bend(np.load(G / 'out' / f'arm-{name}-{f}.npy'))))[c.on][on].astype(float)
    k = (P * (A + B)).mean() / 2 / both; own = (P ** 2).mean() / both; r = k if f != 'one shot' else 1.
    print(f'{f:<24} kept {k:.2f}  its power {own:.2f}  foreign {own - r * r:.2f}', flush=True)
