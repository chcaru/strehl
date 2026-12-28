"""Point 3, first half: through on the finish's own merge at a place, four ways of handing it in. How near the finished picture is it, in steps of 255?"""
from base import *
S0 = stack(os.environ['NEAR_MASTER']); t = through('green-scarab-a2', on=S0); print(t, flush=True)
m = np.rot90(sys.modules['bench.photograph'].opened(S0.master), S0.turn)
def told(name, codes):
    d = np.abs(np.asarray(codes).astype(np.int32) - np.asarray(t.codes)).max(-1) / 257.
    on = d > 0; print(f'{name:58}: {int(on.sum())} px differ; over 1 step {int((d > 1).sum())}, over 4 {int((d > 4).sum())}, most {d.max():.2f}; middle one of those that differ {np.median(d[on]) if on.any() else 0:.2f}', flush=True)
for n, (x, y) in ((0, (4137, 4517)), (1, (1712, 3474)), (2, (0, 0))):
    w = window(KEPT / SCARAB[n]).wide
    if n < 2:
        pass
    else:
        x, y = w.where(w.shape[0] / 2, w.shape[1] / 2); x, y = int(x), int(y)
    w = window(KEPT / SCARAB[n], at=(x, y), size=400); R = 40; at = near._box(w, x, y, R); mask = near.disc(w, x, y, R, at); x0, y0 = w.where(0, 0)
    own = np.array(m[y0 + at[0].start:y0 + at[0].stop, x0 + at[1].start:x0 + at[1].stop], np.float32)
    print('place', n, x, y, 'px in it', int((mask > 0).sum()))
    told('  the master\'s own light, by run', t.run([(y0 + at[0].start, x0 + at[1].start, own, mask)])[0])
    told('  what the window kept of its fill, w.whole', t.lay((w, w.whole, (x, y, R))).codes)
    try: told('  the same through finish(w)', t.lay((w, finish(w), (x, y, R))).codes)
    except Exception as e: print('  finish(w):', type(e).__name__, str(e)[:300])
    with card('through 1'): a = fold(w, filled_by=w.build)
    told('  today\'s fold(w)', t.lay((w, a, (x, y, R))).codes)
    print('  fold against w.whole, most', np.abs(a.light - w.whole).max())
