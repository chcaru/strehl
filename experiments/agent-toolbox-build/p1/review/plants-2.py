"""Ten new faults for the second look, one at a time, in a copy: which do the lane's tests catch? Chosen before any was run.

    BENCH_PROGRAM=<strehl> python plants-2.py <an empty folder of your own>
The first line is the clean copy, which must pass.
"""
import os, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parents[4]
PLANTS = {
    '0: nothing changed': ('look.py', 'BLOCK, LIT, BLACK = 16, 32, 2', 'BLOCK, LIT, BLACK = 16, 32, 2'),
    '1: a mark that stands only in a switch row of the record is not read':
        ('renders.py', 'for r in [note, *rows]', 'for r in [note]'),
    '2: masters that tie in cures are not named when the weights differ':
        ('renders.py', 'len(r.cures) == len(self.best.cures)]', 'r.worth == self.best.worth]'),
    '3: with a whole at hand, one place asked for is judged by all places ever asked for':
        ('develop.py', 'self.kind = self.judged(rect)           # of this place', 'self.kind = self.judged()           # of this place'),
    '4: .kinds keeps the last place and not the worst':
        ('look.py', 'worst[k] = max(worst[k], kind, key=_rank)', 'worst[k] = kind'),
    '5: the share of skin gone black is divided by all that is lit, ground too':
        ('look.py', 'enumerate((lit & on, gone & on, gone & ~on))', 'enumerate((lit, gone & on, gone & ~on))'),
    '6: a preset that its person changed shows the old file':
        ('develop.py', 'ph.digest(q, real, frame.note())', 'ph.digest(real, frame.note())'),
    '7: a waiter that gives up takes the lock of the one who holds it':
        ('pace.py', '_drop(ticket, lock if got else None)', '_drop(ticket, lock)'),
    '8: a number given out again is never noticed':
        ('pace.py', 'abs(float(born[1]) - now) > 2', 'abs(float(born[1]) - now) > 2e12'),
    '9: an answer typed by the asking agent is marked only if it signs with its own name':
        ('offer.py', "if who == note['asked_by'] else", "if a['by'] == note['asked_by'] else"),
    '10: Display P3 is named and not turned into sRGB':
        ('develop.py', '    return _in_srgb(path, a)', '    return a'),
}
root = pathlib.Path(sys.argv[1])
env = {k: v for k, v in os.environ.items() if k not in ('BENCH_STORE', 'BENCH_LOCKS', 'BENCH_AUTHOR', 'BENCH_LANE')}
for name, (file, old, new) in PLANTS.items():
    folder = root / name.split(':')[0]
    shutil.rmtree(folder, ignore_errors=True)
    for part in ('scripts', 'shelf', 'crates/strehl-ui/src/export-presets.rs', 'crates/strehl-cli/src/switches.toml'):
        a, b = HERE / part, folder / part
        b.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(a, b, ignore=shutil.ignore_patterns('__pycache__')) if a.is_dir() else shutil.copyfile(a, b)
    p = folder / 'scripts/bench' / file
    text = p.read_text('utf-8')
    assert text.count(old) == 1, (name, text.count(old))
    p.write_text(text.replace(old, new), 'utf-8')
    run = subprocess.run([sys.executable, 'test-bench-p1.py'], cwd=folder / 'scripts', env=env, capture_output=True, text=True, encoding='utf-8',
                         errors='replace')
    failed = [line for line in run.stderr.splitlines() if line.startswith(('FAIL:', 'ERROR:'))]
    print('CAUGHT' if run.returncode else 'MISSED', '|', name, '|', '; '.join(failed) or run.stderr.strip().splitlines()[-1], flush=True)
    shutil.rmtree(folder, ignore_errors=True)
