"""The look at the cures: each bar's cure taken out, in a COPY of the tree (the text of the reviewed head put back), then the cured text again; and removals."""
import pathlib, re, subprocess, sys, os
R = pathlib.Path('G:/strehl-work/tb-review-arms/tree'); B = R / 'scripts/bench'
env = {k: v for k, v in os.environ.items() if k not in ('BENCH_PROGRAM', 'BENCH_STORE', 'BENCH_LOCKS', 'BENCH_HOME', 'BENCH_HISTORY')}
S, A, P, N, H, F, G = 'strength.py', 'arms.py', 'price.py', 'nets.py', 'sheet.py', 'finish.py', 'help.py'
M = [
 ('nothing changed', P, "nets.OVER", "nets.OVER"),
 ('BAR 1: the count over 1.25 %', P, "held.net(v) > nets.OVER", "held.net(v) > OVER"),
 ('BAR 2, page: every merge switch is shown by arms', G, "if name in FOLDS else", "if True else"),
 ('BAR 2, refusal: older, said of all of the merge', A, "    if about and about.get('stage') == 'merge':\n        return (f'{name} acts in the merge, and is none", "    if about and about.get('stage') == 'merge':\n        return f'{name}: it acts in the merge: it may be older than this source'\n        return (f'{name} acts in the merge, and is none"),
 ('BAR 2, list: one switch too many', A, "'PYRAMID_POOLED_RATIO", "'HOT_SITES PYRAMID_POOLED_RATIO"),
 ('BAR 2, list: one of finish gone', A, "GLINT_LAYER_CORE_TEST ", ""),
 ('NEW: the breadth of a net is not asked', P, "np.ones((2, 2), np.uint8)", "np.ones((1, 1), np.uint8)"),
 ('NEW: breadth of 4 by 4 wanted', P, "np.ones((2, 2), np.uint8)", "np.ones((4, 4), np.uint8)"),
 ('* 2 net counted near a cut', P, "                to[~d.inside] = 0\n", ""),
 ('* 4 dim light has no floor', N, "DIMMEST = 30.", "DIMMEST = .001"),
 ('* 6 grain takes lit cells', P, "(d.top < DRAWN) & (light < lit / 2)", "(d.top < DRAWN)"),
 ('* 9 finest detail of unsure cells', P, "use = shot.sure & (power > HELD * noise)", "use = power > HELD * noise"),
 ('* 10 finest detail under the noise', P, "use = shot.sure & (power > HELD * noise)", "use = shot.sure"),
 ('* 11 finest worse near a cut', P, "worse = use & self.likeness['inside'] &", "worse = use &"),
 ('* 13 unlike shots count', S, "& (self.alike > SAME) &", "&"),
 ('* 14 cells under the noise', S, "real = (best > 9 * _white() ** 2) &", "real = (best > 0) &"),
 ('* 15 near a cut edge', S, "near = np.ones(s.real.shape, bool) if whole else s.grid.off(EDGE)", "near = np.ones(s.real.shape, bool)"),
 ('* 17 with_rims not withheld', S, "self.with_rims[name] = told(s.figures(mine, self.cells | rims))", "self.with_rims[name] = s.figures(mine, self.cells | rims)"),
 ('* 18 apart not withheld', S, "{g: told(s.figures(mine, use)) if", "{g: s.figures(mine, use) if"),
 ('* 23 master of another exposure', S, "if row is None or abs(fit.sum() / (row * full).sum() - 1) > .1:", "if row is None:"),
 ('* 24 window not in the key', A, "'window': (w.folder / 'window.sha256').read_text().strip(), ", ""),
 ('* 26 without not in the key', A, "'without': without, ", ""),
 ('* 29 measured not in the key', A, "'measured': _sha(numbers.read_bytes()) if numbers else None", "'measured': 'x' if numbers else None"),
 ('* 30 another build silent', A, "elif not told.get('same_build', True):", "elif False:"),
 ('* 36 not cleared unsaid', G, "if about.get('rung') != 'not-cleared'", "if True"),
 ('  1 net over 3 %', P, "held.net(v) > nets.OVER", "held.net(v) > 3."),
 ('  5 edge of the place', N, "        out[:edge] = out[-edge:] = out[:, :edge] = out[:, -edge:] = 0\n", ""),
 ('  8 tint against today', P, "its(shot.colours)", "its(a)"),
 ('  20 against the first shot alone', S, "self.mean(P[n] * B[n] + Q[n] * A[n]) / 2", "self.mean(P[n] * A[n])"),
 ('  27 recipe not in the key', A, "'recipe': recipe, 'planes'", "'planes'"),
 ('  31 closed switches', A, "    closed.switches(recipe)\n", ""),
]
only = sys.argv[1:]
for n, (what, file, old, new) in enumerate(M):
    if only and str(n) not in only: continue
    p = B / file; b = p.read_bytes(); t = b.decode('utf-8').replace('\r\n', '\n')
    if old != new and t.count(old) != 1: print(n, 'NOT FOUND', t.count(old), what, flush=True); continue
    try:
        p.write_bytes(t.replace(old, new).encode())
        r = subprocess.run([sys.executable, '-B', 'scripts/test-bench-arms.py'], cwd=R, env=env, capture_output=True, text=True)
    finally: p.write_bytes(b)
    bad = re.findall(r'^(?:FAIL|ERROR): (\w+)', r.stderr, re.M)
    print(n, 'SEEN    ' if bad else 'NOT SEEN', what, '|', re.search(r'Ran \d+', r.stderr)[0], ' '.join(sorted(set(bad))[:2]), flush=True)
