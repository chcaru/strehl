"""The page's own way to see it: look([S, a], at=...) and develop(a, name=...) on a made photograph; and the missing record twice."""
import os, sys, pathlib
G = pathlib.Path('G:/strehl-work/tb-review-window-finish'); H = G/'cold'
os.environ.update(BENCH_STORE=str(H), BENCH_PROGRAM=str(G/'bin/strehl.exe'), TEMP=str(G/'temp'), TMP=str(G/'temp'), LOCALAPPDATA=str(G/'local'))
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-window-finish/scripts')
from bench import *
m = made_stack(); w = window(m.stack, at=m.places['pit'], size=200, store=m.store); a = finish(w)
f = w.folder/'finish.json'; keep = f.read_bytes(); f.unlink()
for _ in (1, 2):
    w = window(m.stack, at=m.places['pit'], size=200, store=m.store)
    try: finish(w); print('finished')
    except Exception as e: print('refused:', str(e).splitlines()[-1][-230:])
f.write_bytes(keep)
