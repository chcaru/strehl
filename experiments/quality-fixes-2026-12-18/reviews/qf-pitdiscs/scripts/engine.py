"""The engine's own folds of a kept or edited window, on the processor, one turn of the PC's queue for each call.
python engine.py window:recipe[:unclamped] ...     kept in run/<window>/engine-<recipe>[-unclamped].npz, upright, the wide window"""
import sys, pathlib, numpy as np, bench
from bench.render import held
H = pathlib.Path('G:/strehl-work/qf-review-pitdiscs')
RULE = {'STREHL_PYRAMID_COARSE_EVIDENCE': 'relative-contrast'}
RECIPES = {'plain': {}, 'rule': RULE}
def one(job):
    win, recipe, *rest = job.split(':'); un = 'unclamped' in rest; card = 'card' in rest
    out = H / 'run' / win / ('engine-%s%s.npz' % (recipe, '-unclamped' if un else ''))
    if out.exists(): return
    out.parent.mkdir(parents=True, exist_ok=True)
    w = bench.Window(H / 'store' / win, H / 'bin/strehl-r5.exe', H / 'store').wide
    a = bench.fold(w, RECIPES[recipe], without='clamp' if un else None, on='card' if card else 'processor', filled_by=w.build)
    keep = dict(light=a.light)
    if not un and not card: keep |= dict(winner=np.array([np.int16(v) for v in a.winner]), sure=np.array(a.sure, np.float16), chosen=np.array([np.zeros(a.light.shape[:2], np.uint8) if c is None else np.uint8(c * 255) for c in a.chosen]))
    np.savez(out, **keep); print(job, 'kept', a.light.shape, a.about['frames'], flush=True)
if __name__ == '__main__':
    with held('folds of a kept window on the processor: ' + ' '.join(sys.argv[1:])[:80], 10):
        for job in sys.argv[1:]: one(job)
