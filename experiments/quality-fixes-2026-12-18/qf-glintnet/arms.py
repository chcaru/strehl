"""The engine's own folds of the kept windows, kept as arrays under OUT/folds.     python arms.py <program> <tag> <window> <arm> ...

arms: today (what the window was filled with, a's haze rule among it), plain (the haze rule off), and each of them with `+whole`; `today+whole@processor` folds on the processor.
Set BENCH_LOCKS and BENCH_HOME, so that each start of the program waits for its turn on the card. One turn for each arm."""
from common import *
import hashlib
import os
from bench import fold, render

WHOLE = {'STREHL_SITE_LIFT_DETAIL': 'whole'}

if __name__ == '__main__':
    program, tag, name = sys.argv[1:4]; to = OUT / 'folds'; to.mkdir(exist_ok=True); assert os.environ.get('BENCH_LOCKS')
    w = Window(STORE / KEPT[name], program=program, store=OUT / 'store', turn=1).wide
    for arm in sys.argv[4:]:
        base, _, where = arm.partition('@'); recipe = {} if base.startswith('plain') else dict(w.recipe)
        if base.endswith('+whole'): recipe |= WHOLE
        with render.held('glintnet %s' % arm, need=14):
            a = fold(w, recipe, on=where or 'card', filled_by=w.build).light
        a = np.ascontiguousarray(a); np.save(to / f'{name}-{arm.replace("@", "-")}-{tag}.npy', a)
        print(name, arm, tag, a.shape, 'sha256', hashlib.sha256(a.tobytes()).hexdigest()[:16], '| from the kept whole: %.3f DN at most' % np.abs(a - w.whole).max(), flush=True)
