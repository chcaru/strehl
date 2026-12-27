"""Point 5: checks of the reviewer's choosing taken out, one at a time, in a COPY of the tree (REVIEW: G:/.../tree). Does any test of
test-bench-arms.py fail?   python kill.py [number ...]"""
import pathlib, re, subprocess, sys, os
R = pathlib.Path('G:/strehl-work/tb-review-arms/tree'); B = R / 'scripts/bench'
env = {k: v for k, v in os.environ.items() if k not in ('BENCH_PROGRAM', 'BENCH_STORE', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_HISTORY')}
S, A, P, N, H, F, G = 'strength.py', 'arms.py', 'price.py', 'nets.py', 'sheet.py', 'finish.py', 'help.py'
M = [
 ('price: a net counts over 1 %, not 1.25 (the fault mended)', P, "np.argwhere(held.net(v) > OVER)", "np.argwhere(held.net(v) > 1.)"),
 ('price: a net counts over 3 %', P, "np.argwhere(held.net(v) > OVER)", "np.argwhere(held.net(v) > 3.)"),
 ('price: net counted near a cut too', P, "            to[~d.inside] = 0\n", ""),
 ('price: planted at 40 % of the light, not 4', N, "PLANT, BESIDE, SEEN = 4., 32, .1", "PLANT, BESIDE, SEEN = 40., 32, .1"),
 ('net: dim light has no floor', N, "DIMMEST = 30.", "DIMMEST = .001"),
 ('net: edge of the place not blanked', N, "        out[:edge] = out[-edge:] = out[:, :edge] = out[:, -edge:] = 0\n", ""),
 ('price: grain takes lit cells too', P, "(d.top < DRAWN) & (light < lit / 2)", "(d.top < DRAWN)"),
 ('price: grain takes drawn cells too', P, "d.inside & (d.top < DRAWN) & (light < lit / 2)", "d.inside & (light < lit / 2)"),
 ('price: glint tint of today against today', P, "its(shot.colours)", "its(a)"),
 ('price: finest detail of unsure cells too', P, "use = shot.sure & (power > HELD * noise)", "use = power > HELD * noise"),
 ('price: finest detail under the noise too', P, "use = shot.sure & (power > HELD * noise)", "use = shot.sure"),
 ('price: finest worse near a cut told', P, "worse = use & self.likeness['inside'] &", "worse = use &"),
 ('price: finish_only always False', P, "np.array_equal(a, b) and not np.array_equal(*ends)", "False"),
 ('drawing: cells of two unlike shots count', S, "& (self.alike > SAME) &", "&"),
 ('drawing: cells under the noise count', S, "real = (best > 9 * _white() ** 2) &", "real = (best > 0) &"),
 ('drawing: near a cut edge counts', S, "near = np.ones(s.real.shape, bool) if whole else s.grid.off(EDGE)", "near = np.ones(s.real.shape, bool)"),
 ('drawing: few cells of a group are told', S, "if use.sum() >= FEW else dict.fromkeys(SIZES)", "if True else dict.fromkeys(SIZES)"),
 ('drawing: with_rims not withheld', S, "self.with_rims[name] = told(s.figures(mine, self.cells | rims))", "self.with_rims[name] = s.figures(mine, self.cells | rims)"),
 ('drawing: apart not withheld', S, "{g: told(s.figures(mine, use)) if", "{g: s.figures(mine, use) if"),
 ('drawing: light not made steady', S, "mine = s.of(s.bend(t.green).astype(np.float32))", "mine = s.of(t.green.astype(np.float32))"),
 ('drawing: held against the first shot alone', S, "self.mean(P[n] * B[n] + Q[n] * A[n]) / 2", "self.mean(P[n] * A[n])"),
 ('drawing: glints dilated by nothing', S, "(2 * ROUND + 1,) * 2", "(1,) * 2"),
 ('drawing: a tenth of cells whose shots differ is not warned of', S, "elif use.any() and (s.parted[use] < PARTED).mean() > .1:", "elif False:"),
 ('drawing: the master of another exposure', S, "if row is None or abs(fit.sum() / (row * full).sum() - 1) > .1:", "if row is None:"),
 ('arms: window not in the key', A, "'window': window, ", ""),
 ('arms: on= not in the key', A, "'on': on, ", ""),
 ('arms: without not in the key', A, "'without': without, 'on'", "'on'"),
 ('arms: recipe not in the key', A, "'recipe': recipe,\n               'planes'", "\n               'planes'"),
 ('arms: finished not in the key', A, "'finished': bool(finished), ", ""),
 ('arms: measured file not in the key', A, "_sha(pathlib.Path(measured).read_bytes()) if measured else", "'x' if measured else"),
 ('arms: another build is silent when kept', A, "elif not told.get('same_build', True):", "elif False:"),
 ('arms: closed switches', A, "    closed.switches(recipe)\n", ""),
 ('arms: a list for a set of sets', A, "if not isinstance(sets, dict) or not sets:", "if not sets:"),
 ('arms: a half-kept arm', A, "        shutil.rmtree(part, ignore_errors=True)\n", "        pass\n"),
 ('sheet: the light over LIT', H, "LIT = 4000", "LIT = 8000"),
 ('sheet: a word without w', H, "    if w is not None:\n        words", "    if True:\n        words"),
 ('help: 59 merge switches', G, "if about.get('rung') != 'not-cleared'", "if True"),
 ('help: owed not told', G, "    if about.get('owed'):\n", "    if False:\n"),
]
only = sys.argv[1:]
for n, (what, file, old, new) in enumerate(M):
    if only and str(n) not in only: continue
    p = B / file; b = p.read_bytes(); t = b.decode('utf-8').replace('\r\n', '\n')
    if t.count(old) != 1: print(n, 'NOT FOUND', t.count(old), what); continue
    try:
        p.write_bytes(t.replace(old, new).encode())
        r = subprocess.run([sys.executable, '-B', 'scripts/test-bench-arms.py'], cwd=R, env=env, capture_output=True, text=True)
    finally: p.write_bytes(b)
    bad = re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M)
    print(n, 'SEEN    ' if bad else 'NOT SEEN', what, '|', ' '.join(sorted(set(bad))[:3]), flush=True)
