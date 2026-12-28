"""Ten things taken out of a copy, one at a time: does scripts/test-help.py see it?"""
import os, shutil, subprocess, sys, re, pathlib
T = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-find'); C = pathlib.Path('G:/strehl-work/tb-review-find/copy')
if not C.exists():
    C.mkdir(); subprocess.run('git -C "%s" archive 94b3a9133 scripts shelf studies finishes docs/proposals AGENTS.md crates/strehl-cli/src experiments/agent-toolbox-build | tar -x -C "%s"' % (T, C.as_posix()), shell=True, check=True)
B = C / 'scripts/bench'
R = [('help.py', "if best and not outside:\n        out += ['', 'A whole page", "if best:\n        out += ['', 'A whole page", 'pages named under an outside answer'),
     ('help.py', '(outside or BY_HAND)', 'BY_HAND', 'what is said of a camera'), ('help.py', '(0.35 if k < 3 else 0.6)', '0', 'far names dropped'),
     ('help.py', "a_tool = a_tool and not outside", "pass", 'a tool under an outside answer'), ('help.py', "score >= best[0][0] * 0.75", "score >= 0", 'by hand only for what lies near'),
     ('asked.py', 'return whole * hit ** MET', 'return whole', 'the share that is met'), ('asked.py', 'if p[0] is not None or p[-1] >= AS_WELL * most', 'if True', 'an outside block must meet it as well'),
     ('asked.py', "near = [v for v in self.have if len(v) > 3 and one_off(w, v)]", 'near = []', 'a slip of one letter'),
     ('asked.py', 'SAME if group.get(w, set()) & near else 0', '0', 'near-synonyms'), ('asked.py', 'ENOUGH = 0.20', 'ENOUGH = 0.26', 'the line'), ('asked.py', 'ENOUGH = 0.20', 'ENOUGH = 0.12', 'the line, lower')]
env = {**os.environ, 'STREHL_TEST_TMP': 'G:\\strehl-work\\tb-review-find\\tmp'}
def run():
    r = subprocess.run([sys.executable, '-B', str(C / 'scripts/test-help.py'), 'Pages'], capture_output=True, text=True, encoding='utf-8', errors='replace', env=env); return r.returncode, re.findall(r'^(?:FAIL|ERROR): (\S+)', r.stderr, re.M), r.stderr.splitlines()[-3:]
print('as it is', run(), flush=True)
for f, old, new, what in R:
    p = B / f; b = p.read_bytes(); s = b.decode().replace('\r\n', '\n'); assert s.count(old) == 1, (what, s.count(old)); p.write_text(s.replace(old, new), 'utf-8', newline='\n'); c, fell, _ = run(); p.write_bytes(b); print('SEEN  ' if c else 'MISSED', what, fell[:3], flush=True)
