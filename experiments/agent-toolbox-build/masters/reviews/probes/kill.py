"""Takes checks out of a copy of the tree, one at a time: fifteen of the author's by lot (seed 11), and mine. Which does the lane's set see? python kill.py"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, re, shutil, subprocess, importlib.util, random
TREE = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-masters'); COPY = pathlib.Path('G:/strehl-work/tb-review-masters/copy'); src = (TREE / 'experiments/agent-toolbox-build/masters/removals.py').read_text('utf-8')
ns = {}; exec(src[src.index('R=['):src.index('bad=[')], ns); R = ns['R']; print(len(R), 'on the author\'s list')
MINE = [('lies_on', "any(t < HALF for t, _ in told)", "any(t < -9 for t, _ in told)"), ('lies_on', "PART, MANY = 40, .2, .05", "PART, MANY = 40, .8, .05"), ('lies_on', "FILTER = .2 ", "FILTER = .02 "), ('lies_on', "SHIFT, BY = .03, .1", "SHIFT, BY = .09, .1"), ('lies_on', "THERE, BLOCK, HALF = .1, 120, .5", "THERE, BLOCK, HALF = .4, 120, .5"), ('lies_on', "GLINT, OFF = .6, 8", "GLINT, OFF = .6, 60"),
        ('lies_on', "BRIGHT = .002", "BRIGHT = .02"), ('lies_on', "SAME = 1e-4", "SAME = 1e-3"),
        ('mix', "        q, u, o = q[i], u[i], o[i]\n        on = q > 0", "        q, u, o = q[i], u[i], o[i]\n        on = q > .2"), ('mix', "np.ceil(q * 255)", "np.floor(q * 255)"), ('mix', "LIGHT = .02", "LIGHT = .2"), ('mix', "'NOT CLEARED', ", ""), ('mix', "        by = float(by[0] - is_[0])", "        by = .1"), ('mix', "near = cv2.dilate(touched.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * FAR + 1,) * 2)) > 0", "near = touched"),
        ('pieces', "labels[y:y + high, x:x + wide] == row['label']", "labels[y:y + high, x:x + wide] > 0"), ('pieces', "(labels == 0).astype(np.uint8), cv2.DIST_L2", "(labels == 0).astype(np.uint8), cv2.DIST_L1"), ('pieces', "min(max(n + 2 * ROOM, SMALL), all_)", "min(max(n, SMALL), all_)"), ('pieces', "float((m >= level)[inside].mean())", "float((m > 0)[inside].mean())"), ('pieces', " + (' EDGE' if row['on edge'] else '')", ""),
        ('first_look', "if want.get(name) != self.switches.get(name):", "if str(want.get(name)).lower() != str(self.switches.get(name)).lower():"), ('first_look', "        self.no_number, first = not_numbers(self._file)", "        self.no_number, first = not_numbers(self._file); self.no_number = self.no_number if self.no_number > 3 else 0"), ('first_look', "if a != b and not (b is None", "if a and a != b and not (b is None"), ('first_look', "return None\n        try:\n            return tomllib", "return None\n        try:\n            return {} and tomllib")]
if __name__ == '__main__':
    env = {k: v for k, v in os.environ.items() if k not in ('BENCH_PROGRAM', 'BENCH_LOCKS')}
    if not COPY.exists():
        shutil.copytree(TREE / 'scripts', COPY / 'scripts', ignore=shutil.ignore_patterns('__pycache__')); shutil.copytree(TREE / 'shelf', COPY / 'shelf'); (COPY / 'crates/strehl-cli/src').mkdir(parents=True)
        for n in ('switches.toml', 'lib.rs'): shutil.copy(TREE / 'crates/strehl-cli/src' / n, COPY / 'crates/strehl-cli/src' / n)
    CASE = {'first_look': 'FirstLooks', 'lies_on': 'LiesOns', 'mix': 'Mixes', 'pieces': 'PiecesOf'}; run = lambda *a: subprocess.run([sys.executable, '-B', str(COPY / 'scripts/test-bench-masters.py'), '-f', *a], capture_output=True, text=True, env=env)
    r = run(); print('as it is:', r.stderr.strip().splitlines()[-3:], flush=True); picked = [R[i] for i in sorted(random.Random(11).sample(range(len(R)), 15))]
    for who, some in (('the author\'s', picked), ('mine', MINE)):
        seen = 0
        for f, old, new in some:
            p = COPY / f'scripts/bench/{f}.py'; s = p.read_text('utf-8')
            if s.count(old) < 1: print('NOT FOUND', f, old[:80]); continue
            p.write_text(s.replace(old, new, 1), 'utf-8'); r = run(CASE[f]); p.write_text(s, 'utf-8'); fell = re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M); seen += r.returncode != 0
            print(who, f, 'SEEN by ' + (fell or ['?'])[0] if r.returncode else 'MISSED', '|', old[:90].replace('\n', '|'), '->', new[:60].replace('\n', '|'), flush=True)
        print(f'{who}: {seen} of {len(some)} seen', flush=True)
