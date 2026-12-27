import subprocess, shutil, os, sys, pathlib, time
D = pathlib.Path('G:/strehl-work/tb-review-judge'); C = D/'wtcopy'
src = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-judge')
if C.exists(): shutil.rmtree(C)
if True: shutil.copytree(src/'scripts', C/'scripts')
J = C/'scripts/bench/judge.py'; good = (src/'scripts/bench/judge.py').read_text('utf-8')
M = [
 ('8 the glint cells are not left out', "[~glints].sum()), 'farther without", "[glints].sum()), 'farther without"),
 ('11 chance over all kinds', "if k.startswith('by lot')]\n        won", "]\n        won"),
 ('15 the shots 1.2 times too bright', "@ got.matrix))", "* 1.2 @ got.matrix))"),
 ('16 spoilt sides from the new one only', "which = int(r.integers(2))", "which = 1"),
 ('20 the slight blur is not asked', "if far < MOVED * len(d) or far < RIGHT * near:", "if False:"),
 ('21 it is asked of the first picture only', "for name, (near, far), s in sorted(zip(pair.names, moved, strong)", "for name, (near, far), s in sorted(list(zip(pair.names, moved, strong))[:1]"),
 ('22 the warning of grain is left out of the counts', "of_grain(self.numbers, self.names, len(form) == len(self.table))]", "'']"),
 ('23 the warning of grain is left off the sheet', "        lines.append(of_grain(c.numbers, c.names))\n", ""),
 ('24 a grain card fails the reader', "passed = (wrong.get('twin', 1)", "passed = (not wrong.get('grain') and wrong.get('twin', 1)"),
 ('25 grain on both sides of a grain card', "'sides': [grainy, side] if bad == 0", "'sides': [grainy, grainy] if bad == 0"),
 ('26 decks read before are not told', "out += [self._before(), self._grain()", "out += [self._grain()"),
]
pick = sys.argv[1:]
for name, a, b in M:
    if pick and name.split()[0] not in pick: continue
    if good.count(a) != 1: print(name, 'NOT PLANTED', good.count(a)); continue
    J.write_text(good.replace(a, b), 'utf-8', newline='\n'); env = dict(os.environ)
    if not name.startswith(('7 ', '4 ', '8 ')): env.pop('BENCH_PROGRAM', None)
    t = time.time(); p = subprocess.run([sys.executable, 'G:/strehl-work/tb-review-judge/g2.py', str(C/'scripts/test-bench-judge.py'), *(['TwoMasters'] if name.startswith('4 ') else []), '-f'], env=env, cwd=C, capture_output=True, text=True, encoding='utf-8', errors='replace')
    bad = [l for l in p.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))]
    print(f'{name:<58}', 'CAUGHT by '+bad[0][:90] if bad else 'PASSES ALL: '+p.stderr.strip().splitlines()[-1][:80], f'{time.time()-t:.0f} s', flush=True)
