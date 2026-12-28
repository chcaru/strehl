import subprocess, sys, pathlib
T = pathlib.Path('G:/strehl-work/tb-review-outline/mut'); B = T / 'scripts/bench'
M = [('outline', 'a loose hair is never taken', "        rest = loose & (1 - cv2.dilate(body, disc(1)))", "        return []\n        rest = loose"),
 ('outline', 'a faint hair is never taken', "        (H, W), need = body.shape, max(FAINT", "        return []\n        (H, W), need = body.shape, max(FAINT"),
 ('outline', 'black skin is not looked for', "self.black = bool(np.percentile(many, 99) >= 3)", "self.black = False"),
 ('outline', 'the glow is not peeled off', "outer = np.bincount(lab[full == 0], minlength=k) > 2500", "outer = np.zeros(k, bool)"),
 ('outline', 'gaps are not named', "gaps.append((np.s_[y:y + h, x:x + w], on[1:-1, 1:-1], bool(fill[i])))", "pass"),
 ('outline', 'slow edges are not named', "slow = ring & (climb < STEEP)", "slow = ring & 0"),
 ('outline', 'a capture is not refused', "        closed.refuse(folder)\n", ""),
 ('outline', 'islands at black skin are cut at the bridge', "loose & up(cv2.dilate(new, disc(3)))", "loose & 0"),
 ('crumbs', 'what lies near the animal is taken too', "touch[np.unique(lab[apart > 0])] = True", "pass"),
 ('crumbs', 'very faint specks are taken too', "if light < 2 * LOW:", "if False:"),
 ('cover', 'the count outside the mask does not stop it', "            if stray:", "            if False:"),
 ('cover', 'black ground may be painted', "new = np.where((v.max(2) == 0)[..., None], 0, new)", "new = new"),
 ('cover', 'the fault may be its own source', "(own > .5) | ~np.isfinite(cost)", "~np.isfinite(cost)"),
 ('cover', 'the light is not led over', "return np.clip(got + step, 0, 1), (dx, dy)", "return np.clip(got, 0, 1), (dx, dy)"),
 ('cover', 'a master is not refused', "and ph.is_master(path):", "and False:"),
 ('cover', 'the colour profile is lost in a packed file', "iccprofile=icc, description=words", "iccprofile=None, description=words")]
for f, what, a, b in M:
    p = B / f'{f}.py'; s = p.read_text('utf-8'); assert s.count(a) == 1, (what, s.count(a)); p.write_text(s.replace(a, b), 'utf-8')
    q = subprocess.run([sys.executable, '-B', str(T / 'scripts/test-bench-outline.py')], capture_output=True, text=True, encoding='utf-8', errors='replace'); p.write_text(s, 'utf-8')
    print('SEEN' if q.returncode else 'NOT SEEN', '|', f, '|', what, '|', [l.split(' ')[1] for l in q.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))], flush=True)
