"""Ten changes to a copy of stripes.py, one at a time, and a few more: does the call's own set see each?"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import pathlib, shutil, subprocess, re
T = pathlib.Path('C:/strehl-scratch/impl/wt/qf-review-stripes'); C = pathlib.Path('G:/strehl-work/qf-review-stripes/copy')
if not C.exists(): shutil.copytree(T / 'scripts', C / 'scripts', ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(T / 'shelf', C / 'shelf'); (C / 'crates/strehl-cli/src').mkdir(parents=True); [shutil.copy(T / 'crates/strehl-cli/src' / n, C / 'crates/strehl-cli/src' / n) for n in ('switches.toml', 'lib.rs')]
M = [('OVER = 2. ', 'OVER = 3.8 '), ('(10, 8, .82), (18, 16, .55)', '(10, 8, .82)'), ('(10, 8, .82), (18, 16, .55)', '(18, 16, .55)'), ('(10, 8, .82), (18, 16, .55)', '(10, 8, .45), (18, 16, .3)'), ('CHEQUER = .09', 'CHEQUER = 0'), ('GROWS = .7 ', 'GROWS = .82 '), ('EVEN, LINES = .35, .87', 'EVEN, LINES = .35, .5'), ("[v.mean(2)] if v.shape[2] > 1 else []", "[]"), ('if any(c[\'found\'] for c in p) for c in p', 'for c in p'), ('DIM = .03', 'DIM = .3'),
     ('self.least = ROUGH if', 'self.least = LEAST if'), ('light = _light(v, i, j)\n    least', 'light = _light(v, i, j) * 1.3\n    least'), ("a ** 1.1 if self.coded", "a if self.coded"), ('m[tuple(ij.T)] = 1', 'm[tuple(ij.T)] = 1; m[:] = 1')]
run = lambda: subprocess.run([sys.executable, '-B', str(C / 'scripts/test-bench-stripes.py'), '-f'], capture_output=True, text=True)
p = C / 'scripts/bench/stripes.py'; s = p.read_text('utf-8'); r = run(); print('as it is', r.stderr.strip().splitlines()[-3:], flush=True); seen = 0
for a, b in M:
    if a not in s: print('NOT FOUND', a); continue
    p.write_text(s.replace(a, b, 1), 'utf-8'); r = run(); p.write_text(s, 'utf-8'); seen += r.returncode != 0; print('SEEN by ' + (re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M) or ['?'])[0] if r.returncode else 'MISSED', '|', a[:60].replace('\n', '|'), '->', b[:60].replace('\n', '|'), flush=True)
print(seen, 'of', len(M))
