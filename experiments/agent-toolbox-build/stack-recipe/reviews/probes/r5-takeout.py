"""Ten cures of round five taken out of a copy, one at a time; the author's tests must fail."""
import os, subprocess, sys, time
from pathlib import Path
B = Path(r'G:\strehl-work\tb-review-stackrecipe\lane5\scripts\bench')
CURES = [
 ('lay', "open(to, 'xb', buffering=0)", "open(to, 'wb', buffering=0)", 'test_v_nothing'),
 ('lay', "        os.rename(part, at) ", "        os.replace(part, at) ", 'test_v_nothing test_v_the_head'),
 ('lay', "if raw == _list(files) and mine and", "if mine and", 'test_t_'),
 ('lay', "make.sha(at) == digest:", "digest:", 'test_t_ test_o_'),
 ('lay', "            _time(real, was)                            # at once", "            # at once", 'test_o_'),
 ('lay', "if os.path.samestat(os.stat(real), was): ", "if True: ", 'test_v_another'),
 ('make', "if real.is_dir() and any(_shots_in(os.path.join(real, n)) for n in os.listdir(real)):", "if False:", 'test_v_no_place'),
 ('make', "s.st_nlink == 1 and ", "", 'test_v_of_the_cache'),
 ('make', "s.st_mtime_ns >= self.born and ", "", 'test_v_of_the_cache'),
 ('make', "        if self._number() != self.number:", "        if False:", 'test_v_a_capture'),
 ('make', "            os.rename(old.top / LIST, old.top / LIST) ", "            pass ", 'test_v_what_an'),
 ('make', "for at in ('cache', *folders) if not _shots_in(self.top / at)", "for at in ('cache', *folders)", 'test_v_of_the_cache'),
]
for i, (f, old, new, tests) in enumerate(CURES):
    p = B / f'withstack_{f}.py'; whole = p.read_text('utf-8')
    if whole.count(old) != 1: print(i, 'NOT ONE PLACE', whole.count(old), old[:60]); continue
    p.write_text(whole.replace(old, new), 'utf-8', newline='')
    try:
        r = subprocess.run([sys.executable, '-B', str(B.parent / 'test-bench-withstack.py'), *(w for t in tests.split() for w in ('-k', 'Writes.' + t))], env=os.environ, capture_output=True, text=True, encoding='utf-8', errors='replace')
        names = [l.split()[1] for l in r.stderr.splitlines() if l.startswith(('FAIL:', 'ERROR:'))]
        ran = [l for l in r.stderr.splitlines() if l.startswith('Ran')]
        print(i, f, '|', old[:62], '|', 'CAUGHT by ' + ', '.join(sorted(set(names))) if r.returncode else 'NOT CAUGHT', ran, flush=True)
    finally: p.write_text(whole, 'utf-8', newline='')
