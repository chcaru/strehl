import sys, pathlib, io, contextlib, subprocess, json
import numpy as np, cv2
from bench import judge
J = sys.modules['bench.judge']
R = pathlib.Path('G:/strehl-work/tb-review-judge')
m = np.load(R/'tmp/mask.npz')['mask']            # the last run was the dragonfly's: asked anew for the scarab
import types; S = J._photograph('G:/strehl-work/qf-pitcard/whole/scarab-cure3/master.tiff')
m, how = J._animal(types.SimpleNamespace(size=S.size, base=types.SimpleNamespace(S=S)), None)
for k in ('k1','k3','k4'):
    d = judge(R/'d'/k); on = {}
    for q in d.key:
        a = bool(m[q['y']//8, q['x']//8]); on.setdefault((q['check'] or q['kind']), []).append(a)
    print(k, {n: f'{sum(v)} of {len(v)} on the animal' for n, v in on.items()})
for k in ('k2','k4'):
    d = judge(R/'d'/k); s = d.sheet(R/f'{k}.png', title='A render with one side changed', prices=['one sentence of the maker'])
    print(k, s.codes.shape)
a = cv2.imread(str(R/'k4.png')); cv2.imwrite(str(R/'k4-top.png'), a[:1500])
t = subprocess.run([sys.executable, '-B', 'scripts/bench'], capture_output=True, text=True, encoding='utf-8', cwd=r'C:\strehl-scratch\impl\wt\tb-review-judge').stdout
print('first screen', len(t.splitlines()), 'lines; judge on it', 'judge' in t)
