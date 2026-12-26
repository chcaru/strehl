"""What the pit lane's and the reviewers' scripts call `replay`: names and folders only. WIN names the window; its arrays lie where they expect them, as links to this lane's own."""
import os, numpy as np, bench
from common import OUT, window as _open
W = os.environ['WIN']; HOME = OUT; G = OUT / W; (G / 'out').mkdir(exist_ok=True)
def window(): return _open(W)
def upright(w, a): return w._stand(bench._picture(w, a))
def link(src, name):
    if not (G / 'out' / name).exists(): os.link(src, G / 'out' / name)
link(G / 'today.npy', 'my-rule.npy')
if not (G / 'out/lo.npy').exists(): np.save(G / 'out/lo.npy', np.load(G / 'low.npy')); np.save(G / 'out/hi.npy', np.load(G / 'high.npy'))
