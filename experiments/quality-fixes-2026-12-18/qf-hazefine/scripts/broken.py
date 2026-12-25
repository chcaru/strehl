"""Broken versions of the new path, one after the other in this worktree, each put back.    python -B broken.py make      then under the lock: python -B broken.py run
make builds the device's self-test program with each break; run says which the self-test refuses. The processor's break is met by the core's own tests."""
import pathlib
import shutil
import subprocess
import sys
C = pathlib.Path(__file__).resolve().parents[4] / 'crates'
B = pathlib.Path('G:/strehl-work/qf-hazefine/broken')
R = 'strehl-gpu/src/relative-evidence.rs'
BREAKS = {'the copy of level 1 reads one place late': (R, 'self.relative_copy(level1, l.sizes[1], r.evidence(1));', 'self.relative_copy(level1 + 1, l.sizes[1], r.evidence(1));'),
          'every part is joined to the first places': (R, 'b: [first as u32, m as u32, 0, 0],', 'b: [0, m as u32, 0, 0],'),
          'the last part is left out': (R, 'for first in (0..n).step_by(part) {', 'for first in (0..n).step_by(part).take((n / part).max(1)) {'),
          'the other half is read as one run': (R, 'let (runs, run) = if m == n { (1, n * floats) } else { (floats, m) };', 'let (runs, run) = (1, m * floats);')}
if sys.argv[1] == 'make':
    B.mkdir(parents=True, exist_ok=True)
    for i, (f, a, b) in enumerate(BREAKS.values()):
        p, was = C / f, (C / f).read_bytes()
        assert was.count(a.encode()) == 1, a
        try:
            p.write_bytes(was.replace(a.encode(), b.encode()))
            x = subprocess.run(['cargo', 'test', '--locked', '--jobs', '6', '-p', 'strehl-gpu', '--test', 'self-test', '--no-run'], cwd=C.parent, capture_output=True, text=True)
            assert x.returncode == 0 and 'Compiling strehl-gpu' in x.stderr, x.stderr[-2000:]
            exe = x.stderr.split('(')[-1].split(')')[0]
            shutil.copy(C.parent / exe, B / ('b%d.exe' % i))
        finally:
            p.write_bytes(was)
        print('made', i, flush=True)
else:
    for i, n in enumerate(BREAKS):
        x = subprocess.run([str(B / ('b%d.exe' % i)), '--include-ignored', '--nocapture', '--test-threads', '1'], cwd=C / 'strehl-gpu', capture_output=True, text=True, errors='replace')
        t = x.stdout + x.stderr
        print('%-45s %s | %s' % (n, 'REFUSED' if x.returncode else 'NOT SEEN', [s[:230] for s in t.splitlines() if 'finest' in s or 'elative' in s and ('differ' in s or 'panick' in s or 'Err' in s)][:2]), flush=True)
