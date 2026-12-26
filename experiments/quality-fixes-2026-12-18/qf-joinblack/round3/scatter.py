"""Is a borrowed shorter exposure's scatter over the injected model's? Every second plane of both stacks takes its shorter exposure from the plane beside it.
The measure is the review's (reviews/qf-joinblack/round2/shortnoise.py): at sites where the long exposure still gives the light and the shorter one gives it too, their squared difference over the model's power of the two; 1 where the model is right.
    python -B scatter.py join        four places of the dragonfly: two planes with their own shorter exposure (80, 84), two with a borrowed one (77, 89)
    python -B scatter.py             these, and the scarab's places of round 2, own and borrowed apart
A place moved by one photosite between the two must read far over 1 (the last column)."""
import subprocess
import sys

DFLY = {'d84': (84, '2793,3637'), 'd80': (80, '2740,3128'), 'd89': (89, '2789,3552'), 'd77': (77, '2746,3640')}
if sys.argv[1:] == ['join']:
    for out, (plane, at) in DFLY.items():
        subprocess.run([sys.executable, '-B', str(__import__('pathlib').Path(__file__).resolve().parents[1] / 'join.py'), 'G:/strehl-work/qf-joinblack/bin/strehl-m9.exe', 'dragonfly', out, str(plane), at, '192'], check=False)
    sys.exit()
from fin import *
from mine import BLACK, FULL, GAIN, READ2, Place, guard, noise, ramp              # noqa: E402

guard(6)
OWN = G / 'out'
places = {f: (p, 'dragonfly') for f, (p, _) in DFLY.items()} | {'s126': (126, 'scarab'), 's95': (95, 'scarab')}
for n in ('c3860c', 'c4140c', 'c4628c', 't3835c', 't4263c', 't4595c'):
    places[n] = int(next((OWN / n).glob('joined-*.f32')).stem.split('-')[-1]), 'scarab'
found = {}
for f, (k, subject) in places.items():
    if not (OWN / f / 'shots.json').exists():
        continue
    P = Place(f, k)
    s, l = P.ratio * P.short_bare, P.long_bare
    held = (ramp(P.window) > 0) & (P.sixteen_own < BLACK + .75 * FULL)
    calm = held & ((P.high16 - P.low16) < .35 * np.maximum(l, 60) + 4 * noise(l))
    calm[4:] = False
    power = P.ratio ** 2 * (READ2 + GAIN * np.maximum(l, 0) / P.ratio) + noise(l) ** 2
    z, off = ((a - l) ** 2 / power for a in (s, np.roll(s, 1, 1)))
    key = subject, 'borrowed' if k % 2 else 'its own'
    found.setdefault(key, []).append((z[calm], off[calm]))
    print(f, k, *key, '%d sites, mean %.2f, by the middle %.2f' % (calm.sum(), z[calm].mean(), np.median(z[calm]) / .455), flush=True)
for key, v in found.items():
    z, off = (np.concatenate([a[q] for a in v]) for q in (0, 1))
    print(*key, '| %d sites | mean %.2f | by the middle %.2f | over 9 at %.2f %% (the model says 0.27) | moved by a photosite: mean %.1f' % (len(z), z.mean(), np.median(z) / .455, 100 * (z > 9).mean(), off.mean()))
