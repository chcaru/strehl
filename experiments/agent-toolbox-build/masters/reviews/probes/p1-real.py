"""The real masters at the three kept windows, each held against its own record; and each held against the other one's folds. The folds are kept."""
from common import *
for n in WIN:
    w = opened(n); got = {}
    for what, f in (('N', N), ('C', C), ('T', T)):
        with contextlib.redirect_stderr(io.StringIO()): q = lies_on(f, w, **more(w))
        print('##', n, what, short(q), flush=True); got[what] = q.folds
        for k, a in q.folds.items(): np.save(R / 'out' / f'{n}-{what}-{k.replace(" ", "_")}.npy', np.asarray(getattr(a, 'light', a), np.float32))
    for a, b in (('N', 'C'), ('C', 'N'), ('T', 'C'), ('T', 'N'), ('C', 'T'), ('N', 'T')):
        q = lies_on({'N': N, 'C': C, 'T': T}[a], w, folds=got[b]); print('   ', n, f'{a} against the folds of {b}:', q.holds, q.kind, q.instead, flush=True)
