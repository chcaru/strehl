import subprocess, sys, pathlib
T = pathlib.Path('G:/strehl-work/tb-review-outline/mut'); B = T / 'scripts/bench'
M = [('outline', 'all that is slow is peeled deep, dim skin too', "FADES = .07", "FADES = -1."),
 ('outline', 'nothing is peeled deep', "np.where(deep[y:e_] > 0, np.float32(40), np.float32(6))", "np.float32(6)"),
 ('outline', 'a bright even plate counts as bare ground', " * (q.max(-1) < 200).astype(np.uint8)", ""),
 ('cover', 'a patch from unlike surroundings passes', "if worst[-1] <= STRANGE and off <= UNLIKE:", "if worst[-1] <= STRANGE:"),
 ('cover', 'a strange colour passes when recolouring', "            if worst > STRANGE:", "            if False:"),
 ('cover', 'only the best match is tried', "TRIES = 12", "TRIES = 1")]
for f, what, a, b in M:
    p = B / f'{f}.py'; s = p.read_text('utf-8'); assert s.count(a) == 1, (what, s.count(a)); p.write_text(s.replace(a, b), 'utf-8')
    q = subprocess.run([sys.executable, '-B', str(T / 'scripts/test-bench-outline.py')], capture_output=True, text=True, encoding='utf-8', errors='replace'); p.write_text(s, 'utf-8')
    print('SEEN' if q.returncode else 'NOT SEEN', '|', f, '|', what, '|', [l.split(' ')[1] for l in q.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))], flush=True)
