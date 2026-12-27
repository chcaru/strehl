import subprocess, shutil, os, sys, pathlib, time
D = pathlib.Path('G:/strehl-work/tb-review-judge'); C = D/'wtcopy'
src = pathlib.Path(r'C:\strehl-scratch\impl\wt\tb-review-judge')
if not C.exists(): shutil.copytree(src/'scripts', C/'scripts')
J = C/'scripts/bench/judge.py'; good = (src/'scripts/bench/judge.py').read_text('utf-8')
M = [
 ('1 a B counts as nearer for the old one', "0 if new(q) == 1 else 2]", "0 if new(q) == 0 else 2]"),
 ('2 answers given again are not LATE', "            key['opened'] = 'before these answers'\n", "            pass\n"),
 ('3 changed answers are counted', "    if hashlib.sha256(text).hexdigest() != key.get('filed'):", "    if False:"),
 ('4 SAME off', "SAME = .9 ", "SAME = -9 "),
 ('5 two slips forgiven', "few = lambda n: 1 if n >= 3 else 0", "few = lambda n: 2 if n >= 3 else 0"),
 ('6 a repeat without its sides changed', "{'check': 'again', 'a': 1 - q['a'], 'twice': q}", "{'check': 'again', 'a': q['a'], 'twice': q}"),
 ('7 each master under its own white', "pair.codes = [pair.base.whole(), _laid(pair.base, put, room)]", "pair.codes = [pair.base.whole(), develop(other, settings).whole()]"),
 ('8 the glint cells are not left out', "[~glints].sum()), 'farther without", "[glints].sum()), 'farther without"),
 ('9 mine: the names stand on the page', "below brighter. Tap", "below brighter. ' + ' '.join(pair.names) + '. Tap"),
 ('10 mine: lots also off the animal', "take('by lot', lot(on & good), many['by lot'])", "take('by lot', lot(good), many['by lot'])"),
 ('11 mine: chance over all kinds', "if k.startswith('by lot')]\n        won", "]\n        won"),
 ('12 mine: PICKED is not said on the sheet', "name = {'picked': 'PICKED',", "name = {'picked': 'BY LOT',"),
 ('13 mine: a second shot is never shown', "two if share[1, q].max() > floor and", "two if share[1, q].max() < -9e9 and"),
 ('14 mine: by numbers turned', "'nearer': int((d < -LEAD).sum())", "'nearer': int((d > LEAD).sum())"),
 ('15 mine: the shots are not shown under the first ones light', "@ got.matrix))", "* 1.2 @ got.matrix))"),
 ('16 mine: blurred check always on the new one', "which = int(r.integers(2))", "which = 1"),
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
