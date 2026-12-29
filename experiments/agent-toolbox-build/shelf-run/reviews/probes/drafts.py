"""The four programs drafted before the table: their own made tests, and the same tests with the tool doing nothing or blurring."""
import os, sys; sys.path.insert(0, os.environ['MEMGUARD']); import memguard; memguard.limit(2)
import hashlib, pathlib, traceback, cv2, numpy as np
D = pathlib.Path(sys.argv[1])
def ended(m, f):
    try: m[f](); return 'passes'
    except AssertionError as e: return f'FAILS at line {traceback.extract_tb(e.__traceback__)[-1].lineno} {e}'
    except Exception as e: return f'ends with {type(e).__name__}: {e}'[:120]
for n, f in (('mend', 'mend'), ('ground', 'ground'), ('light-map', 'light_map'), ('square-count', 'square_count')):
    t = (D / n / f'{n}.py').read_text('utf-8'); m = {}; exec(compile(t, n, 'exec'), m)
    print(n, hashlib.sha256(t.encode()).hexdigest()[:16], '| small', ended(m, 'small'), '| harm', ended(m, 'harm'))
    if n != 'square-count':
        for what, g in (('nothing', lambda a, *b, **k: {'light': a.copy(), 'patches': 1}), ('blur', lambda a, *b, **k: {'light': cv2.GaussianBlur(a, (0, 0), 6), 'patches': 1})):
            m[f] = g; print('   ', what, ended(m, 'small'))
    if n == 'mend':
        m = {}; exec(compile(t, n, 'exec'), m); s = lambda a: np.abs(np.diff(cv2.GaussianBlur(a[..., 1], (0, 0), 1.5)[150])).max()
        for seed in range(2, 8):
            w = m['_skin'](seed); l = w.copy(); at = cv2.circle(np.zeros((300, 300), np.uint8), (150, 150), 14, 1, -1) > 0; l[at] = np.float32([.012, .05, .012]); g = m['mend'](l)
            core = cv2.erode(at.astype(np.uint8), m['_disc'](4)) > 0; off = np.abs(g['light'][core].mean(0) / w.mean((0, 1)) - 1).max()
            print(f"    skin {seed}: patches {g['patches']}, colour still off {off:.2f} (.25), step {s(g['light']) / s(w):.2f} (2.2), clean skin: {m['mend'](w)['patches']} patches")
