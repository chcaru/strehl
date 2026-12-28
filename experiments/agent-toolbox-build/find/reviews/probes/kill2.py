"""Ten things of mine taken out of a copy of d6f3d3cee, one at a time, and three falls of a set: does test-help.py Asking see it?"""
import os, subprocess, sys, re, pathlib, random
T = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-find'); C = pathlib.Path('G:/strehl-work/tb-review-find/copy2')
C.mkdir(); subprocess.run('git -C "%s" archive d6f3d3cee scripts shelf studies finishes docs/proposals AGENTS.md crates/strehl-cli/src experiments/agent-toolbox-build | tar -x -C "%s"' % (T, C.as_posix()), shell=True, check=True)
B = C / 'scripts/bench'
R = [('help.py', "if f[0] >= DOUBT]", "]", 'a weak call under an outside answer'), ('help.py', "if tools and not a_tool and not outside:", "if tools and not a_tool:", 'the shelf under an outside answer'),
     ('help.py', "if how == 'doubt' and about:", "if False:", 'or it is none of them'), ('help.py', "tools shares two of these words" if False else "None of the nearest tools", "No tool", 'the nearest tools'),
     ('asked.py', 'out > call and call < BESIDE * out', 'out > call', 'a call beside an outside reading'), ('asked.py', 'second >= CLOSE * call and call < CLEAR', 'second >= CLOSE * call', 'clear'),
     ('asked.py', "'doubt' if near or", "'doubt' if", 'doubt for a reading outside'), ('asked.py', 'DOUBT, CLOSE, CLEAR = 0.4, 0.9, 0.7', 'DOUBT, CLOSE, CLEAR = 0.3, 0.9, 0.7', 'doubt at .3'),
     ('asked.py', 'AS_WELL = 0.7', 'AS_WELL = 0.85', 'as well, the old figure'), ('asked.py', 'MET = 0.6', 'MET = 0.3', 'the share that is met, half as hard'),
     ('asked.py', 'near = [v for v in self.have if len(v) > 3 and one_off(w, v)]', 'near = []', 'a slip of one letter')]
env = {**os.environ}
def run():
    r = subprocess.run([sys.executable, '-B', str(C / 'scripts/test-help.py'), 'Asking'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env); return r.returncode, re.findall(r'^(?:FAIL|ERROR): (\S+)(?:.*\((?:set|name)=(.*)\))?', r.stderr, re.M), r.stderr.splitlines()[-3:]
def one(f, change, what):
    p = B / f; b = p.read_bytes(); s = b.decode().replace('\r\n', '\n'); n = change(s); assert n != s, what; p.write_text(n, 'utf-8', newline='\n'); c, fell, _ = run(); p.write_bytes(b); print('SEEN  ' if c else 'MISSED', what, fell[:4], flush=True)
print('as it is', run(), flush=True)
for f, old, new, what in R:
    assert (B / f).read_text('utf-8').count(old) == 1, what; one(f, lambda s: s.replace(old, new), what)
def without(name):
    def go(s):
        out, on = [], True
        for l in s.split('\n'):
            if l.startswith('['): on = l != f'[{name}]'; out.append(l); continue
            if on or l.startswith('say:') or not l: out.append(l)
        return '\n'.join(out)
    return go
one('asked.txt', without('undo'), 'all ways of undo'); one('asked.txt', without('- the camera, the lamp and the room'), 'all ways of the camera')
def third(s): r = random.Random(1); return '\n'.join(l for l in s.split('\n') if not l or l[0] in '[#' or l.startswith('say:') or r.random() > .33)
one('asked.txt', third, 'a third of all ways by lot')
