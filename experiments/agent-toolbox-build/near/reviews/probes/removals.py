"""Point 7: the lane's cures taken out one at a time, in a copy of the tree; which tests fail? python -B removals.py [name]"""
import subprocess, sys, pathlib, re, os
T = pathlib.Path('G:/strehl-work/tb-review-near/mut/scripts'); B = T / 'bench'
ALL = [
 ('neighbours kept at half', 'near.py', 'HOLDS = .9 ', 'HOLDS = .5 '),
 ('the edge does not yield', 'near.py', 'YIELD = .7, 12', 'YIELD = 1., 0'),
 ('a rim passes for sharp', 'near.py', 'only = np.array([alike[k] >= ALIKE and max(there(k - FAR), there(k + FAR)) < FALLS * root[k] for k in range(n - 1)])', 'only = np.ones(n - 1, bool)'),
 ('overlap: the last one laid wins', 'near.py', 'm = m * np.clip(1 - (off[q] - depth[at]) / 2, 0, 1)', 'pass'),
 ('a named plane is not kept to', 'near.py', 'if best is not None:\n        only', 'if False:\n        only'),
 ('nothing is given back', 'grid.py', "for _ in range(3):\n            new", "for _ in range(0):\n            new"),
 ('given back over what was lost too', 'grid.py', '(self._over(new) & ~mine)', '(self._over(new) | mine)'),
 ('one net of cells', 'grid.py', 'for i in (0, half) for j in (0, half)]', 'for i in (0,) for j in (0,)]'),
 ('places of all depths are one', 'grid.py', 'REACH, PLANES = 12, 3', 'REACH, PLANES = 12, 999'),
 ('no second measure of the fall', 'grid.py', '(d.real | d.falls)', 'd.real'),
 ('a cut edge is judged', 'grid.py', '(d.real | d.falls) & d.inside', '(d.real | d.falls)'),
 ('nets forget where they begin', 'drawing.py', "zip(w.where(*begin), (nx, ny))", "zip(w.where(0, 0), (nx, ny))"),
 ('a filled place takes the light', 'through.py', 'np.where((hold | (m <= 0))', 'np.where(((m <= 0))'),
 ('no matrix of colours', 'through.py', 'v = v @ self._matrix(w)', 'v = v * 1'),
 ('shots of a card without a rim', 'through.py', 'RIM = 48 ', 'RIM = 0 '),
 ('two finishes may be compared', 'judge.py', 'if p.bare.key != base.key:', 'if False:'),
 ('inside= takes a rule and drops it', '__init__.py', 'if rule is not None or fields or placebo is not None or leave_out:\n            raise ValueError(\'inside=', 'if False:\n            raise ValueError(\'inside='),
 ('the clamp of a mended merge is answered', '__init__.py', "        if self.near:\n            raise NotTold", "        if False:\n            raise NotTold"),
 ('a mend has no words of its own', 'near.py', "a._whose = f'", "a._not = f'"),
 ('a place need not be sharp to be sure', 'near.py', 'return a, b, best, bool(only.any())', 'return a, b, best, True'),
]
def test():
    r = subprocess.run([sys.executable, '-B', str(T / 'test-bench-near.py')], capture_output=True, text=True)
    return re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M), r.stderr.strip().splitlines()[-1]
print('as it stands:', test(), flush=True)
for name, file, old, new in ALL:
    if len(sys.argv) > 1 and sys.argv[1] not in name: continue
    f = B / file; text = f.read_text('utf-8')
    if text.count(old) != 1: print(f'{name}: NOT FOUND {text.count(old)}'); continue
    try: f.write_text(text.replace(old, new), 'utf-8', newline='\n'); got = test()
    finally: f.write_text(text, 'utf-8', newline='\n')
    print(f'{"CAUGHT" if got[0] else "NOT CAUGHT":11} {name}: {", ".join(got[0]) or got[1]}', flush=True)
