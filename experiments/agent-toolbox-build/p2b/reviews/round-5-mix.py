"""What the page's roads give for the mix's own map: has an agent the other capture on the grid of this one, to draw a mask from both?
  BENCH_PROGRAM= BENCH_HISTORY= STREHL_EDIT_HISTORY=on python round-5-mix.py <fresh folder>"""
import sys; sys.path.insert(0, r'C:\strehl-scratch\impl\root'); import memguard; memguard.limit(2.5)
import contextlib, io, os
from pathlib import Path
import numpy as np
sys.path.insert(0, 'C:/strehl-scratch/impl/wt/tb-review-p2b/scripts')
os.environ['BENCH_STORE'] = str(Path(sys.argv[1]).resolve() / 'store'); Path(os.environ['BENCH_STORE']).mkdir(parents=True)
import bench
from bench import history as h
with contextlib.redirect_stdout(io.StringIO()):
    S = bench.stack(['made with settings', 'made crossed'], name='two lights')
    other = bench.develop(S.passes[1])
    a, b = bench.develop(S).whole().astype('f4') / 65535, other.whole().astype('f4') / 65535
print('the two wholes as they come:', a.shape, b.shape, '| the fit:', S.passes[1].fit)
with contextlib.redirect_stdout(io.StringIO()):
    n = h.layer(S, other, after='curve', name='for the map').lines[0]
    on = bench.develop(S).whole().astype('f4') / 65535
    h.undo(S, step=n)
fine = lambda v: v[300:700, 200:440].mean(-1) - v[300:700, 200:440].mean()
print('one road: laid whole, read, taken off. Largest shift that this corrects at the middle:', np.round(S.passes[1].fit.shift, 1))
print('how alike the crossed picture is to itself on the grid of S: as it comes %.3f, laid %.3f' % (np.corrcoef(fine(b).ravel(), fine(on).ravel())[0, 1], np.corrcoef(fine(on).ravel(), fine(on).ravel())[0, 1]))
