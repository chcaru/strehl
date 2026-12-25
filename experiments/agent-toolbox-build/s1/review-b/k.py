"""`lost`'s refusals and the edges of its page, on the made stack; `why` too."""
import bench, numpy as np; from bench.render import held
def tried(n, f):
    try: print(n, '->', str(f()).split('\n')[0][:260])
    except Exception as e: print(n, '-> REFUSED', type(e).__name__, str(e)[:330])
m = bench.made_stack(); at = m.places['mirror']
with held('lost and why on the made stack', 12):
    w = bench.window(m.stack, at=at, size=128, store=m.store)
    f = bench.lost(w, at, size=96, shots=False); print(f); print(f.read, f.unplaced, f.files, f.light.shape)
    for n, kw in (('stack', dict(stack=m.stack)), ('map', dict(map='x')), ('turn', dict(turn=1)), ('program', dict(program='x')), ('switches', dict(switches={}))): tried('shots=False with ' + n, lambda: bench.lost(w, at, size=96, shots=False, **kw))
    tried('a folder, shots=False', lambda: bench.lost(m.stack, at, size=96, shots=False)); tried('grid', lambda: bench.lost(w, 'grid'))
    tried('no map in the window', lambda: ((w.folder / 'map.txt').rename(w.folder / 'map.away'), bench.lost(w, at, size=96))[1]); (w.folder / 'map.away').rename(w.folder / 'map.txt') if (w.folder / 'map.away').exists() else None
    try: one = bench.window(m.stack, at=at, size=128, store=m.store, switches={'STREHL_PIXEL_SHIFT': 'off'})
    except Exception as e: one = None; print('no single window:', str(e)[:200])
    if one is not None: print('single?', len(one.about['sites'])); tried('single shots, shots=False', lambda: bench.lost(one, at, size=96, shots=False)); tried('single shots', lambda: bench.lost(one, at, size=96)); tried('why there', lambda: bench.why(one, *at))
    x, y = at; a = bench.why(w, x, y); b = bench.why(w, x, y, dict(w.recipe)); print('same recipe named: no new fold', a.recipe == b.recipe, b._other == ''); tried('filled_by wrong', lambda: bench.why(w, x, y, filled_by='abc')); tried('outside', lambda: bench.why(w, 5, 5)); tried('hull', lambda: str(bench.why(w, x, y, {'STREHL_HULL': 'off'})).replace('\n', ' / ')[-600:])
    print('sizes', w.sizes, 'chosen None at', [c is None for c in w._told[0].chosen])
