"""Card jobs of the review of qf-pitcard, each under one ticket and one slot.   python -B jobs.py tests | whole | finish <subject> ... | same <label>=<window folder> <set>[+set...] ..."""
from lib import *
import bench, contextlib, glob, hashlib, re, shutil, subprocess, threading, time
from bench import pace
TOP = ME.parent; T = TOP / 'tmp'; LOG = TOP / 'log'; MINE = TOP / 'bin/strehl-review.exe'; MAIN = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main.exe'); LANE = 'qf-review-pitcard'
LEAN = {'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'}
os.environ.update(LEAN | {'STREHL_CAPTURES': 'G:/none/a', 'STREHL_FOURSHOT_CAPTURES': 'G:/none/b'} | {k: str(T) for k in ('TEMP', 'TMP')} | {'LOCALAPPDATA': str(TOP / 'local')})
def room():
    t = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:/strehl-scratch/impl/root/mem.ps1'], capture_output=True, text=True).stdout; return [float(v) for v in re.findall(r'_gb=([\d.]+)', t)[:2]] or [0, 0]
@contextlib.contextmanager
def held(what, short=True):
    """`short`: under five minutes, so that gpu3.lock may be taken too."""
    root = pathlib.Path(os.environ['BENCH_LOCKS']); q = root / 'queue'; t = got = slot = None
    try:
        while True:
            if t is None or not t.exists(): t = pace.take(q, LANE, what)
            if t.name in pace.turns(q)[:3] and not (root / 'quiet.flag').exists() and min(room()) >= 14:
                for name in ('gpu3.lock', 'gpu2.lock', 'gpu.lock') if short else ('gpu.lock', 'gpu2.lock'):
                    r = root / ('.%s-%d' % (LANE, os.getpid())); r.mkdir(exist_ok=True); text = '%s %s pid %d %s\n%s\n' % (LANE, what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S'), pace.born()); (r / 'owner.txt').write_text(text, 'utf-8')
                    try: r.rename(root / name); got, slot = text, root / name; break
                    except OSError: shutil.rmtree(r, ignore_errors=True)
                if got: break
            time.sleep(2)
        print(what, 'has', slot.name, flush=True); pace._mine.append(threading.get_ident()); yield
    finally:
        if threading.get_ident() in pace._mine: pace._mine.remove(threading.get_ident())
        pace.drop(t, slot or root / 'none', got)
def exe(name): return max(glob.glob(str(TOP / ('target/release/deps/%s-*.exe' % name))), key=os.path.getmtime)
def test(name, crate, *args, **env):
    r = subprocess.run([exe(name), '--include-ignored', '--nocapture', '--test-threads=1', *args], cwd=W / 'crates' / crate, capture_output=True, text=True, errors='replace', env=os.environ | env); (LOG / (name + '.txt')).write_text(r.stdout + '\n' + r.stderr[-6000:] + '\nexit %d\n' % r.returncode, 'utf-8'); print(name, 'exit', r.returncode, flush=True)
digest = lambda f: hashlib.file_digest(open(f, 'rb'), 'sha256').hexdigest()[:16]
SETS = {'form': PITS | FIRST, 'from-1': PITS | FROM1, 'off': {}, 'haze': FIRST, 'haze-from-1': FROM1}
def fold(program, label, folder, what):
    to = TOP / 'same' / label / (program.stem + '-' + what); shutil.rmtree(to, ignore_errors=True); to.parent.mkdir(parents=True, exist_ok=True); head_ = json.loads((folder / 'window.json').read_bytes()); build = head_['build']
    line = [str(program), 'window', str(folder), '--on', 'both', '--out', str(to), '--filled-by', build] + (['--camera', 'ILCE-7CR:100'] if 'STREHL_PYRAMID_PITS' in SETS[what] and not head_.get('noise') else [])
    for k, v in SETS[what].items(): line += ['--set', k + '=' + v]
    r = subprocess.run(line, capture_output=True, text=True, env={k: v for k, v in os.environ.items() if not k.startswith('STREHL_') or k in LEAN})
    if r.returncode: print(label, what, program.stem, 'FAILED', r.stderr[-1200:], flush=True); return None
    (to / 'said.txt').write_text(r.stderr); d = json.loads((to / 'fold.json').read_text())['differ']; s = [digest(to / ('light-%s.f32' % on)) for on in ('card', 'processor')]; print(label, what, program.stem, 'card against processor', json.dumps(d), s, flush=True)
    for f in to.glob('*.f32'): f.unlink()
    return s
job, *rest = sys.argv[1:] if __name__ == "__main__" else [""]
if job == 'tests':
    with held('made stacks, sums'): test('pit_review', 'strehl-gpu')
elif job == 'floors':
    with held('strict tests', short=False): test('pit_review', 'strehl-gpu'); test('pit_floors', 'strehl-gpu', STREHL_GPU_PROFILE='1')
elif job == 'whole':
    with held('made stacks, sums and whole', short=False): test('pit_review', 'strehl-gpu'); test('pits_review_whole', 'strehl-cli', PITS_WHOLE_PROGRAM=str(MINE))
elif job == 'finish':
    with held('finished arms', short=False):
        for n in rest:
            w = bench.Window(KEPT / n, MINE, HOME, 1); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]
            v = bench.finish(w, CHOSEN[n], on='card', measured=L / ('numbers-%s.json' % n), camera='ILCE-7CR:100', filled_by=w.build); np.save(OUT / n / 'card.npy', v.merge); np.save(OUT / n / 'finished-card.npy', v.light); print(n, 'done', flush=True)
        w = bench.Window(ME / 'kept/near', MINE, HOME, 1); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]; np.save(OUT / 'dragonfly/fold-near.npy', bench.fold(w, {}, on='card', filled_by=w.build).light); print('near done', flush=True)
elif job == 'same':
    todo = [(p.split('=')[0], pathlib.Path(p.split('=', 1)[1].rsplit(':', 1)[0]), s) for p in rest for s in p.rsplit(':', 1)[1].split('+')]
    while todo:
        with held('kept windows, card and processor', short=False):
            began = time.time()
            while todo and time.time() - began < 390 and not (pathlib.Path(os.environ['BENCH_LOCKS']) / 'quiet.flag').exists():      # a part of ten minutes at most
                label, folder, s = todo.pop(0); a = fold(MINE, label, folder, s)
                if a and 'STREHL_PYRAMID_PITS' not in SETS[s]: b = fold(MAIN, label, folder, s); print(label, s, "main's program:", 'THE SAME BYTES' if a == b else 'OTHER BYTES', flush=True)
elif job == 'near':
    with held('dragonfly, planes 90 to 115'):
        w = bench.Window(ME / 'kept/near', MINE, HOME, 1); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]; np.save(OUT / 'dragonfly/fold-near.npy', bench.fold(w, {}, on='card', filled_by=w.build).light); print('near done')
