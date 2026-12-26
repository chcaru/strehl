"""h2-3: which step of the matte takes the hairs? The finishing agent's own matte.py is run on a crop of 1,600 px round each hair, in scratch, as it is and with one step
left out at a time: A the last one, that drops loose thin pieces; B the one that keeps only what is joined to the sure animal; C the peeling of glow; then two or three of them together. Lost px of the line (the master's ridge over 1.5 DN on ground that is black in the chosen picture) that come back name the step.
Fails on: a crop too small to hold the sure animal (the first run must then differ from the saved matte: the agreement is given)."""
import sys
sys.path.insert(0, r'C:\strehl-scratch\impl\root')
import memguard
memguard.limit(2.5)
import pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'scripts'))
import mat
import numpy as np
import cv2
mat.guard(2.4)
S = mat.G / 'agent-develop-scarab'; D = 'G:/strehl-work/qf-hunt2/verify/matte/'; pathlib.Path(D + 'look').mkdir(parents=True, exist_ok=True)
src = (S / 'matte.py').read_text(encoding='utf8').replace('from place import D', 'D = %r' % D)
step = [l for l in src.split('\n') if l.lstrip().startswith('body = keep(body, lambda n, l, st: (st[:, 4] > 400)')]; assert len(step) == 1
JOIN = 'body = keep(weak, lambda n, l, st: np.bincount(l.ravel(), core.ravel(), n) > 0)'; assert src.count(JOIN) == 1 and src.count('body &= 1 - peel') == 1
src = src.split("    c, r = np.flatnonzero(body.any(0))")[0] + "\n"
up = np.load(S / 'up.npy', mmap_mode='r'); al = np.load(S / 'alpha.npy', mmap_mode='r'); H, W = up.shape[:2]; n = 800
for x, y in ((3694, 6550), (3602, 6634), (2402, 8178), (4790, 6806), (3870, 6390)):
    X, Y = min(max(x - n, 0), W - 2 * n) // 8 * 8, min(max(y - n, 0), H - 2 * n) // 8 * 8
    np.save(D + 'up.npy', np.array(up[Y:Y + 2 * n, X:X + 2 * n])); r = {}
    for v in ('', 'A', 'B', 'C', 'AB', 'AC', 'BC', 'ABC'):
        code = src
        if 'A' in v: code = code.replace(step[0], '    pass')
        if 'B' in v: code = code.replace(JOIN, 'body = weak.copy()')
        if 'C' in v: code = code.replace('body &= 1 - peel', 'pass')
        ns = {'__name__': 'x'}; exec(compile(code, 'matte', 'exec'), ns); ns['main'](); r[v] = np.load(D + 'alpha.npy').astype('f4') / 255
    b = np.s_[y - Y - 60:y - Y + 60, x - X - 60:x - X + 60]; o = np.array(al[y - 60:y + 60, x - 60:x + 60]).astype('f4') / 255
    l = np.load(D + 'up.npy', mmap_mode='r')[b].mean(-1) * mat.WHITE; q = cv2.GaussianBlur(l - cv2.GaussianBlur(l, (0, 0), 6), (0, 0), .8); m = (q > 1.5) & (o < .05)
    k, lab, st, _ = cv2.connectedComponentsWithStats(m.astype('u1'), connectivity=8); m = np.isin(lab, [j for j in range(1, k) if max(st[j, 2:4]) >= 10])
    print((x, y), 'agrees with the saved matte in %.1f %%; line px lost %d; matte there with steps left out:' % (100 * (abs(r[''][b] - o) < .1).mean(), m.sum()), ' '.join('%s %.2f' % (v or 'none', r[v][b][m].mean() if m.any() else 0) for v in r))
