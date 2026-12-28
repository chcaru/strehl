"""Restorations that lies_on has not seen: the record's merge, finished by the program with other kernels, against the folds that are kept (finished with the numbers of the window's own render).
Three forms: every colour a little weaker or stronger, one colour alone, another width. Each once right, and once with the lift switch missing: the call must pass the first and refuse the second."""
from common import *
import importlib; fool = importlib.import_module('p2-fool')
K = json.load(open(FIN)); ks = K['restoration']['Kernels']; print([(k['radius'], len(k['taps'])) for k in ks], flush=True)
def other(strong=(1, 1, 1), width=0):
    out = json.loads(json.dumps(K)); out['key'] = None
    for k, s in zip(out['restoration']['Kernels'], strong):
        r = k['radius']; a = np.array(k['taps'], float).reshape(2 * r + 1, 2 * r + 1); d = np.zeros_like(a); d[r, r] = 1; total = a.sum()
        if width: a = a + width * (cv2.GaussianBlur(a, (0, 0), .8, borderType=cv2.BORDER_CONSTANT) - a)
        a = d * total + s * (a - d * total); k['taps'] = [float(np.float32(v)) for v in (a * total / a.sum()).ravel()]
    return out
FORMS = {'all 3 % weaker': other((.97,) * 3), 'all 2 % stronger': other((1.02,) * 3), 'red 6 % weaker': other((.94, 1, 1)), 'red stronger, blue weaker': other((1.04, 1, .96)), 'wider': other(width=.03), 'all .5 % weaker': other((.995,) * 3), 'all 15 % weaker': other((.85,) * 3)}
if __name__ == '__main__':
    for n in sys.argv[1].split(','):
        w = opened(n); G = {p.stem.split('N-')[1].replace('_', ' ', 1): np.load(p) for p in sorted((R / 'out').glob(f'{n}-N-with*.npy'))}; G = {k: G[k] for k in sorted(G, key=lambda k: k != 'with all')}
        with contextlib.redirect_stderr(io.StringIO()): full = L._sets(w, first_look(N).switches)[0]
        for name, form in FORMS.items():
            file = R / 'out/other.json'; file.write_text(json.dumps(form), 'utf-8'); m = more(w) | {'measured': str(file)}
            for what in ('with all', 'without STREHL_SITE_LIFT_DETAIL'):
                s = {k: v for k, v in full[what].items() if v is not None}; s = w.recipe | s; s = {k: v for k, v in s.items() if full[what].get(k, 1) is not None}
                try:
                    with contextlib.redirect_stderr(io.StringIO()), contextlib.redirect_stdout(io.StringIO()): a = arms(w, {'x': full[what]}, finished=True, **m)['x']
                    v = np.asarray(getattr(a, 'light', a), np.float32); np.save(R / 'out' / f'{n}-other-{name.replace(" ", "_").replace("%", "pc")}-{"right" if what == "with all" else "lift_missing"}.npy', v)
                    q = fool.ask(v, w, G); print(n, f'{name:<28}', f'{what.replace("STREHL_", ""):<26}', q.holds, q.kind, {k: round(q.figures[k], 6) for k in ('away', 'near', 'filter', 'cells') if k in q.figures}, 'way of the lift', q.way['without STREHL_SITE_LIFT_DETAIL'], flush=True)
                except Exception as e: print(n, name, what, type(e).__name__, str(e)[:300].replace(W, ''), flush=True)
