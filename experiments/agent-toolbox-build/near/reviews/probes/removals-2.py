"""Point 7: the lane's cures taken out one at a time, in a copy of the tree; which tests fail? python -B removals.py [name]"""
import subprocess, sys, pathlib, re, os
T = pathlib.Path('G:/strehl-work/tb-review-near/mut/scripts'); B = T / 'bench'
ALL = [
 ('strength forgets what is kept', 'grid.py', ' * (1 - max(held[p, q], 0))', ''),
 ('only() leaves every place in', 'grid.py', '[self.inside[k] for k in which]', 'self.inside'),
 ('the finest band is a coarse one', 'drawing.py', '_blur(a, .5) - _blur(a, 1.)', '_blur(a, 2.) - _blur(a, 4.)'),
 ('the finest detail of the last pair, not the best', 'drawing.py', 'self.crisp[better] = (_mean(now[3] * last[3], c) / np.maximum(self._plain[k], 1e-9))[better]', 'self.crisp[:] = _mean(now[3] * last[3], c) / np.maximum(self._plain[k], 1e-9)'),
 ('the note beside a picture has no marks', 'through.py', "'marks': self.marks}, indent=1", "'marks': []}, indent=1"),
 ('a bare merge carries no mark', 'through.py', 'marks_of_light(light, np.array_equal(v, w.whole))', '[]'),
 ('a rule hides the mark of a mend', 'rule.py', "*mark['marks'], *says]", "*mark['marks']]"),
 ('a fifth of finest detail does not come first', 'grid.py', '(c[5] < CRISP) + (c[5] < SOFT)', '(c[5] < SOFT)'),
 ('a place may reach over the edge of the window', 'grid.py', 'min(p.r + GROW, p.x - x0, p.y - y0, x0 + wide - p.x, y0 + h - p.y)', 'p.r + GROW'),
 ('no card without a photograph', 'through.py', 'if on is None and not let and not take:', 'if False:'),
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
