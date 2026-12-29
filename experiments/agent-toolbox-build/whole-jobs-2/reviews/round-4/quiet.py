"""with-a-program.py as a person starts it, --no-wait, against made lock folders: with the room guard's words in the flag, with the sign of a dead job, with none."""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import os, pathlib, subprocess, tempfile
W = pathlib.Path('C:/strehl-scratch/impl/wt/tb-review-wholejobs4')
root = pathlib.Path(tempfile.mkdtemp(prefix='quiet-'))
none = root / 'strehl.exe'; none.write_bytes(b'no program')
for what, words in (('the room guard', 'raised by the room guard: room 7.5 GB, under 8.\n'), ('a keeper, empty', ''), ('a keeper with a line of born of nobody', 'the keeper\nborn 4 1.0\n')):
    locks = root / what.replace(' ', '-').replace(',', ''); locks.mkdir(); (locks / 'quiet.flag').write_text(words)
    p = subprocess.run([sys.executable, '-B', str(W / 'experiments/agent-toolbox-build/with-a-program.py'), '--no-wait', 'help'], capture_output=True, text=True,
                       env=os.environ | {'BENCH_PROGRAM': str(none), 'BENCH_HISTORY': str(none), 'BENCH_STORE': str(root), 'BENCH_LOCKS': str(locks), 'FAKE': '1'}, timeout=900) if words[:10] != 'the keeper' else None
    if p: print(what, '|', p.returncode, '|', p.stdout.strip(), p.stderr.strip()[-300:], '| the flag stands:', (locks / 'quiet.flag').exists(), flush=True)
sys.path.insert(0, str(W / 'scripts')); from bench import pace
locks = root / 'a-keeper-with-a-line-of-born-of-nobody'
print('a flag with `born` of a program that is gone:', end=' '); pace.sweep(locks, print); print('stands:', (locks / 'quiet.flag').exists())
