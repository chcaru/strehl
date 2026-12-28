"""How much of the animal the kept windows cover, and the merge of the newer final folded again at each: python -B base.py

The newer final is a mix of two whole renders. Both are folded here from the kept planes and mixed by the mask of that mix. Then the finish's
light of this is held against the whole mix: a merge that is not the newer final's would show here."""
from setup import *                                                             # noqa: F403

line = cv2.imread(str(HERE.parents[2] / 'finishes/green-scarab-a2/chosen/outline.png'), 0) > 127
kept, judged = (np.zeros(line.shape, bool) for _ in range(2))
W = {n: (opened(n, 0), opened(n, 500), opened(n)) for n in WINDOWS}
for n, (a, b, _) in W.items():
    for w, m in ((a, kept), (b, judged)):
        x, y = w.where(0, 0)
        m[y:y + w.shape[0], x:x + w.shape[1]] = True
    print(n, 'kept', a.where(0, 0), a.shape[::-1], 'judged', b.where(0, 0), b.shape[::-1], 'planes', len(a.numbers))
n = line.sum()
for name, m in (('kept', kept), ('judged by lost, 500 px off the cut edges', judged)):
    print(f'{name}: {int(m.sum())} px, of the animal {int((m & line).sum())} of {int(n)} px = {(m & line).sum() / n:.1%}', flush=True)
whole = np.rot90(bench.photograph.opened(MIX / 'master.tiff'), 1)
for name, (*_, w) in W.items():
    m, (x, y) = glints(w)[..., None], w.where(0, 0)
    cure = np.array(merged(w, CURE).light, np.float32)
    v = cure + m * (np.asarray(merged(w, ONE).light, np.float32) - cure)
    np.save(OUT / f'base-{name}.npy', v)
    f = np.asarray(finished(w, v).light, np.float32)
    root = lambda a: np.sqrt(np.maximum(a, 0))
    d = np.abs(root(f) - root(np.asarray(whole[y:y + w.shape[0], x:x + w.shape[1]], np.float32)))[244:-244, 244:-244].max(-1)
    print(f'{name}: finished, against the whole mix, root of the light, 1 = the sensor\'s white: middle {np.median(d):.5f}, 99 % {np.quantile(d, .99):.5f}, 99.9 % {np.quantile(d, .999):.5f}, most {d.max():.3f}',
          flush=True)
