"""Point 2: arms on real kept windows. Kept, used again, not used again when the program or a switch differs; the lock seen from outside."""
from rev import *
import bench, threading, time, json
from bench import arms, render, fold
A = sys.modules['bench.arms']
L = pathlib.Path(os.environ['BENCH_LOCKS']); seen, stop = set(), threading.Event()
def watch():
    while not stop.is_set():
        for d in L.glob('gpu*.lock'):
            try: t = (d / 'owner.txt').read_text('utf-8', 'replace')
            except OSError: continue
            if 'tb-review-arms' in t: seen.add((d.name, ' '.join(t.split())[:60]))
        for t in (L / 'queue').glob('*tb-review-arms*'): seen.add(('ticket',))
        time.sleep(.05)
threading.Thread(target=watch, daemon=True).start()
def taken():
    time.sleep(.2); s = sorted({v[0] for v in seen}); seen.clear(); return s
H, L_, O, P = 'STREHL_PYRAMID_COARSE_EVIDENCE', 'STREHL_SITE_LIFT_DETAIL', 'STREHL_PYRAMID_ONE_EXPOSURE', 'STREHL_PYRAMID_PITS'
haze = {H: 'relative-contrast'}
SETS = {'today': {}, 'whole': {L_: 'whole'}, 'untied': {O: 'untied'}, 'both': {O: 'untied', L_: 'whole'}, 'pits': haze | {P: 'two-reads'}, 'haze': haze}
for n in sys.argv[1:]:
    w = opened(n).wide; more = dict(filled_by=w.build, camera=None if w.about.get('noise') else 'ILCE-7CR:100')
    sets = SETS | {'near': {'planes': range(w.numbers[len(w.numbers) // 3], w.numbers[len(w.numbers) // 3] + 60)}}
    t = time.time(); a = arms(w, sets, **more); print('=====', n, w.shape, 'made', a.made, f'{time.time()-t:.0f} s', 'locks', taken()); print(a)
    b = arms(w, sets, **more); print('again: made', b.made, 'locks', taken(), 'same bytes', all(np.array_equal(a[k].light, b[k].light) for k in a))
    if n == 'scarab-1':
        with render.held('review: plain folds beside', need=14):
            print('as fold gives it:', all(np.array_equal(fold(w, w.recipe | sets[k], **more).light, a[k].light) for k in ('today', 'both')))
        taken()
        with render.held('review: inside a hold', need=14): c = arms(w, {'today': {}, 'other value': {O: 'on'}}, **more)
        print('one value differs: made', c.made, taken())
        w.program = pathlib.Path('G:/strehl-work/help-run/bin/strehl-main-016109183.exe')
        c = arms(w, {'today': {}}, **more); print('older program: made', c.made, 'same light', np.array_equal(c['today'].light, a['today'].light), c.program[:12], a.program[:12])
        try: arms(w, {'whole': {L_: 'whole'}}, **more)
        except ValueError as e: print('older program, new switch:', str(e)[-200:])
        w.program = None
        j = json.loads((a.folders['whole'] / 'arm.json').read_text()); print('arm.json holds', {k: (v if k != 'camera' else v) for k, v in j['key'].items()})
        c = arms(w, {'today': {}}, filled_by=w.build); print('without camera=: made', c.made, 'same light', np.array_equal(c['today'].light, a['today'].light))
        n2 = arms(w, {'default said aloud': {L_: 'sizes'}}, **more); print('a default said aloud: made', n2.made)
stop.set()
