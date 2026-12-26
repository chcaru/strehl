"""Insert: the eight probes, cold, on the head's bench and program (or, with `old`, on 701af5dcf's)."""
import os, sys, pathlib, json, io, contextlib
G = pathlib.Path('G:/strehl-work/qf-review-glintlines'); old = 'old' in sys.argv; H = G/('ins-old' if old else 'ins-new'); H.mkdir(exist_ok=True)
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(G/('bin/base.exe' if old else 'bin/f7.exe')), TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local')); sys.dont_write_bytecode = True
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/%s/scripts' % ('tb-review-window-finish' if old else 'tb3-window'))
import numpy as np; from bench import *
def t(what, f):
    e = io.StringIO()
    try:
        with contextlib.redirect_stderr(e), contextlib.redirect_stdout(e): r = f()
        print('--', what, '->', repr(r)[:420])
    except Exception as x: print('--', what, '->', type(x).__name__, str(x)[-420:].replace('\n', ' '))
    s = [l for l in e.getvalue().splitlines() if 'cut edge' in l or 'wait' in l]; print('      said:', s[:2]) if s else None
m = made_stack(); w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
t('1 edges: folded anew, whole', lambda: (finish(w).edge, finish(w, light=w.whole).edge))
t('1 same light', lambda: float(abs(finish(w).light-finish(w, light=w.whole).light).max()*65535))
d = ' '.join(finish.__doc__.split()); print('2, 6 page:', 'recovered' in d, 'within' in d, '6.3 GB' in d)
r = json.loads((w.folder/'finish.json').read_bytes()); p = H/'n.json'
p.write_text(json.dumps(r | {'from': 'recovered by a fit'})); t('3 a file', lambda: finish(w, measured=p))
for gone in ('beyond', 'gains', 'matrix', 'subject', 'ceiling', 'noise', 'ceilings', 'build', 'key'):
    p.write_text(json.dumps({k: v for k, v in r.items() if k != gone})); t(f'4 without {gone}', lambda: float(abs(finish(w, measured=p).light-finish(w).light).max()*65535))
f = w.folder/'finish.json'; f.unlink(); t('5 no numbers', lambda: finish(w)); t('5 alone is no way round', lambda: finish(w, alone=True))
w = window(m.stack, at=m.places['pit'], size=200, store=m.store); print('5 opened again: finish.json there', (w.folder/'finish.json').is_file()); t('5 finish after it', lambda: finish(w))
