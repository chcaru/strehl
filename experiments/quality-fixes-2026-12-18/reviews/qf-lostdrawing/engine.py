"""Engine jobs of this review, each under one card slot of the sprint's three, the ticket among the oldest three.
   python -B engine.py near                      folds of the subset windows: near (90 to 115), wide (60 to 150)
   python -B engine.py shots <subject> x,y,index ...   those kept planes through the engine's restoration and colour, no glint layer -> out/<subject>/shots/<x>-<y>.npz"""
from lib import *
import bench, contextlib, re, shutil, subprocess, threading, time
from bench import pace
os.environ.update({'STREHL_DECODE_THREADS': '4', 'STREHL_READ_AHEAD_MB': '2048', 'STREHL_PYRAMID_WORKERS': '2'})
def room():
    t = subprocess.run(['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', 'C:/strehl-scratch/impl/root/mem.ps1'], capture_output=True, text=True).stdout; return [float(v) for v in re.findall(r'_gb=([\d.]+)', t)[:2]] or [0, 0]
@contextlib.contextmanager
def held(what):
    root = pathlib.Path(os.environ['BENCH_LOCKS']); q = root / 'queue'; t = got = slot = None
    try:
        while True:
            if t is None or not t.exists(): t = pace.take(q, 'qf-review-pitdiscs', what)
            if t.name in pace.turns(q)[:3] and not (root / 'quiet.flag').exists() and min(room()) >= 14:
                for name in ('gpu.lock', 'gpu2.lock', 'gpu3.lock'):
                    r = root / ('.qf-review-pitdiscs-%d' % os.getpid()); r.mkdir(exist_ok=True); text = 'qf-review-pitdiscs %s pid %d %s\n%s\n' % (what, os.getpid(), time.strftime('%Y-%m-%d %H:%M:%S'), pace.born()); (r / 'owner.txt').write_text(text, 'utf-8')
                    try: r.rename(root / name); got, slot = text, root / name; break
                    except OSError: shutil.rmtree(r, ignore_errors=True)
                if got: break
            time.sleep(3)
        print(time.strftime('%H:%M:%S'), what, 'has', slot.name, flush=True); pace._mine.append(threading.get_ident()); yield
    finally:
        if threading.get_ident() in pace._mine: pace._mine.remove(threading.get_ident())
        pace.drop(t, slot or root / 'none', got)
P = pathlib.Path(os.environ['BENCH_PROGRAM'])
if __name__ == '__main__':
    if sys.argv[1] == 'near':
        with held('near planes'):
            for name in ('near', 'wide'):
                w = bench.Window(ME / 'kept' / name, P, HOME, 1); x, y, a, b = w._rect; w._place = [x + OFF, y + OFF, a - 2 * OFF, b - 2 * OFF]
                np.save(OUT / ('dragonfly/fold-%s.npy' % name), bench.fold(w, {}, filled_by=w.build).light); print(name, 'folded', flush=True)
    else:                                      # one ticket for every subject whose shots are still wanted: want.json, the place and the plane's index
        W_ = json.loads((OUT / 'want.json').read_text()); todo = [(n, x, y, k) for n in SUBJECTS for x, y, k in W_[n] if not (OUT / n / 'shots' / ('%d-%d.npz' % (x, y))).exists()]
        if not todo: sys.exit()
        with held('single shots'):
            for n, k in sorted({(n, k) for n, _, _, k in todo}):
                at = [(x, y) for a, x, y, b in todo if (a, b) == (n, k)]; (OUT / n / 'shots').mkdir(exist_ok=True); x0, y0, *_ = frame(n); w = bench.Window(KEPT / n, P, HOME, 1); x_, y_, a, b = w._rect; w._place = [x_ + OFF, y_ + OFF, a - 2 * OFF, b - 2 * OFF]
                v = bench.finish(w, {'STREHL_GLINT_LAYER': 'off'}, light=plane(n, k), measured=L / ('numbers-%s.json' % n), camera='ILCE-7CR:100', filled_by=w.build).light
                for x, y in at: i, j = y - y0 - OFF, x - x0 - OFF; np.savez(OUT / n / 'shots' / ('%d-%d.npz' % (x, y)), cut=v[i - 80:i + 80, j - 80:j + 80], plane=numbers(n)[k])
                print(n, 'plane', numbers(n)[k], at, flush=True)
