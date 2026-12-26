"""The bench's drawing and price, on the finished masters brought back to camera colours, window by window.   MEM_GB=6 python -B hunt.py harsh|crossed"""
from lib import *
from bench import drawing, price
c = sys.argv[1]; M = np.linalg.inv(np.load(OUT / f'matrix-{c}.npy').astype('f8')).astype('f4'); R = {}
for q, (x0, y0, w) in enumerate(windows(c)):
    A = lambda a: part(c, a, y0, y0 + w.shape[0], x0, x0 + w.shape[1]) @ M
    u = A('unset'); d0 = drawing(w, u); print('=====', c, 'window', q, 'unset:', str(d0)[:700], flush=True)
    for x, y in PAIRS[c]:
        if not {x, y} <= set(have(c)): continue
        a = u if x == 'unset' else A(x); b = A(y); db = drawing(w, b); p = price(w, a, b); print(f'--- {y} against {x}: drawing', db.back(d0 if x == 'unset' else drawing(w, a))); print(p, flush=True); R[f'{q}/{x}/{y}'] = [list(map(float, v[:2])) if not isinstance(v, str) else v for v in p.worst][:20]; p.save(OUT / f'price-{c}-{q}-{x}-{y}.png'); del a, b, p, db
(OUT / f'hunt-{c}.json').write_text(json.dumps(R, default=str))
