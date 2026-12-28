"""The one-exposure merge with the cure's restoration, by my build, and against the author's arrays."""
import sys
sys.argv = [sys.argv[0], r'G:\\strehl-work\\tb-review-engine-recipe\\bin\\strehl-0a1d03718.exe', 'arr', 'none']
exec(open('G:/strehl-work/tb-review-engine-recipe/win.py').read())
AFTER = {'STREHL_GLINT_LAYER_RING': 'layer', 'STREHL_GLINT_LAYER_CONSERVE': '3'}
(G / 'arr').mkdir(exist_ok=True)
for n in ('scarab-3', 'scarab-2'):
    w = place(n)
    for arm, sw in (('one', ONE), ('cure', PITS)):
        with render.held('review arrays', need=14):
            f = bench.finish(w, sw | AFTER | {FROM: str(KEPT / OF['scarab-3'] / 'finish.json')}, filled_by=w.build)
        np.save(G / f'arr/{n}-{arm}.npy', f.light)
        t = np.load(f'G:/strehl-work/tb-engine-recipe/out/{n}-{arm}.npy', mmap_mode='r')
        print(n, arm, 'the same bits as the author\'s array:', t.shape == f.light.shape and bool((np.asarray(t) == f.light).all()), flush=True)
