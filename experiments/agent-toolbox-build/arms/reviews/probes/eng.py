"""The engine's own test class of test-bench-arms.py, and two checks that the plain tests miss, asked with the program. In the COPY of the tree."""
import os, pathlib, re, subprocess, sys
R = pathlib.Path('G:/strehl-work/tb-review-arms/tree'); p = R / 'scripts/bench/arms.py'; b = p.read_bytes()
env = dict(os.environ, STREHL_TEST_TMP='G:/strehl-work/tb-review-arms/tmp')
for what, old, new in (('as it is', '', ''), ('without not in the key', "'without': without, 'on'", "'on'"), ('finished not in the key', "'finished': bool(finished), ", '')):
    t = b.decode().replace('\r\n', '\n'); assert not old or t.count(old) == 1
    try:
        p.write_bytes((t.replace(old, new) if old else t).encode())
        r = subprocess.run([sys.executable, '-B', 'scripts/test-bench-arms.py', 'ByTheEngine'], cwd=R, env=env, capture_output=True, text=True)
    finally: p.write_bytes(b)
    print(what, '| exit', r.returncode, re.findall(r'^(?:FAIL|ERROR|Ran|OK).*', r.stderr, re.M), r.stderr[-300:].replace('\n', ' ') if r.returncode else '', flush=True)
