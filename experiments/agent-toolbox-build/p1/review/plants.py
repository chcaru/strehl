"""Five faults put into a copy of the lane's Python, one at a time: which do its tests catch?

    BENCH_PROGRAM=<strehl> PYTHONUTF8=1 python plants.py <an empty folder of your own>

The five were chosen before any was run. Each is one small change that would make the toolbox say something false.
"""
import os, pathlib, shutil, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parents[4] / 'scripts'
PLANTS = {
    'a: dim skin gone black is counted from 128 of 255 on, not from 32':
        ('look.py', 'BLOCK, LIT, BLACK = 16, 32, 2', 'BLOCK, LIT, BLACK = 16, 128, 2'),
    'b: own code at a place without the light round it that Develop reads':
        ('develop.py', 'HALO = 192 ', 'HALO = 0 '),
    'c: a call 260 px beside a hidden fault finds it':
        ('hunt.py', "f['reach'] = max(60, f['size'])", "f['reach'] = max(260, f['size'])"),
    'd: a picture is known without the master that it was made from: a new merge shows the old picture':
        ('develop.py', 'self.key = ph.digest(self.program, ph.fingerprint(S.master), S.turn,', 'self.key = ph.digest(self.program, S.turn,'),
    'e: a place read off a reduced file is given back as if the file were full size':
        ('photograph.py', 'x, y = x * frame.size[0] / size[0], y * frame.size[1] / size[1]', 'x, y = x * 1.0, y * 1.0'),
}
root = pathlib.Path(sys.argv[1])
env = {k: v for k, v in os.environ.items() if k not in ('BENCH_STORE', 'BENCH_LOCKS', 'BENCH_AUTHOR')}
for name, (file, old, new) in PLANTS.items():
    folder = root / name[0]
    shutil.rmtree(folder, ignore_errors=True)
    shutil.copytree(HERE, folder, ignore=shutil.ignore_patterns('__pycache__'))
    p = folder / 'bench' / file
    text = p.read_text('utf-8')
    assert text.count(old) == 1, (name, text.count(old))
    p.write_text(text.replace(old, new), 'utf-8')
    run = subprocess.run([sys.executable, 'test-bench-p1.py'], cwd=folder, env=env, capture_output=True, text=True, encoding='utf-8',
                         errors='replace')
    failed = [line for line in run.stderr.splitlines() if line.startswith(('FAIL:', 'ERROR:'))]
    print('CAUGHT' if run.returncode else 'MISSED', '|', name, '|', '; '.join(failed) or run.stderr.strip().splitlines()[-1], flush=True)
