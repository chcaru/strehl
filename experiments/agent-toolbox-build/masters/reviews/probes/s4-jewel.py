"""Point 7. The black jewel beetle's newest whole merge, held against folds of its kept window by main's kept program under the switches of its record. The chosen one beside it, as a control."""
from common import *
import re, traceback
J = pathlib.Path(W + 'qf-pitcard/whole/beetle-cure/master.tiff'); NUM = W + 'qf-glintlines/work/beetle-finish.json'
CH = [p for p in map(pathlib.Path, sys.argv[1:])]
hide = lambda s: re.sub(r'[A-Za-z]:[\\/][^\s"\']*', '(path)', str(s))
print('program', bench.closed.__name__ and __import__('hashlib').sha256(open(__import__('os').environ['BENCH_PROGRAM'], 'rb').read()).hexdigest()[:12], flush=True)
with contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()): w = window(W + 'tb3-window/store3/beetle', store=str(R / 'store'))
print('window', w.shape, 'place', w.about['place'], 'planes', len(w.numbers), 'middle', w.where(w.shape[0] // 2, w.shape[1] // 2), flush=True)
kept = {}
for name, f in [('newest', J)] + [(f'control {i}', p) for i, p in enumerate(CH)]:
    try:
        q = first_look(f); print('==', name, q.sha[:12], 'sound', q.sound, 'wrong', hide(q.wrong), 'unknown', hide(q.unknown), 'switches off the desktop\'s', F_.beyond(q.switches) if q.switches else None, flush=True)
    except Exception as e: print(name, 'first_look', type(e).__name__, hide(e)[:400], flush=True)
    try:
        q = lies_on(f, w, measured=NUM, camera='ILCE-7CR:100', filled_by=w.build); print(hide(q)); print(short(q), flush=True)
        for k, a in q.folds.items(): kept[name, k] = np.asarray(getattr(a, 'light', a), np.float32); np.save(R / 'out' / f'jewel-{name.replace(" ", "")}-{k.replace(" ", "_")}.npy', kept[name, k])
        print('at', q.at, 'marks', [getattr(a, 'marks', None) for a in q.folds.values()][:1], flush=True)
    except Exception as e: print(name, 'lies_on', type(e).__name__, hide(e)[:900], flush=True)
