"""Change C taken apart: the 2 px differences by several rules on the same levels (round 4 otherwise). For each: NEW weave on glints (my count of round 3), and what is left of the REAL finest detail away from glints.
Finest detail: green less its blur of 0.7 px, red and blue likewise; against the plane that is sharp in the 24 px block (picked before any form was made). Kept = slope of the form on the plane (1: all of it, noise of the plane pulls all arms down alike); alike = correlation.
Blocks: 24 px or more from any glint, evidence, the plane's finest detail at least 3 times its noise.     WIN=<window> python changec.py"""
import sys, os, numpy as np, cv2, last5 as l, weave as W; from orient import upright
s = l.St(os.environ['WIN']); z = np.load(W.r.G / 'out/blocks.npz'); C = 24; c0 = W.weave(W.A); H = W.halo; ids = W.ids; cnt = lambda m: np.bincount(W.own[H & m], minlength=W.N + 1)[ids]
import bench, pathlib; w = bench.Window(pathlib.Path('G:/strehl-work/tb3-window/store3') / s.W).wide; s2 = z['s2']; h, wd = s2.shape; sharp = np.zeros((h * C, wd * C, 3), np.float32); big = s2.repeat(C, 0).repeat(C, 1)
for k in np.unique(s2): p = np.asarray(w.planes[int(k)])[:h * C, :wd * C]; sharp[big == k] = p[big == k]
fine = lambda v: v - cv2.GaussianBlur(v, (0, 0), .7); cut = lambda a: a[:h * C, :wd * C].reshape(h, C, wd, C, *a.shape[2:]).mean((1, 3), dtype=np.float64); far = cut((W.dist < 24).astype('f4')) == 0; e = 13; ok = np.zeros((h, wd), bool); ok[e:-e, e:-e] = True
fs = [fine(np.ascontiguousarray(sharp[..., i])) for i in range(3)]; en = (np.ones((C, C)) / C / C)[None]; noise = np.random.default_rng(1).standard_normal((600, 600)).astype('f4'); nf = fine(noise).var(); L = cut(sharp); V = np.stack([cut(f * f) for f in fs], -1); edge = np.zeros((h * C, wd * C), bool); edge[::C] = edge[:, ::C] = True
good = ok & far & (z['common'] > .8) & (z['light'] > 20) & (V[..., 1] > 9 * nf * (1.8 + .4 * L[..., 1])); print(s.W, 'blocks', good.sum(), 'of', ok.sum(), '| glints', len(ids))
def told(name, v):
    c = W.weave(v[..., 1]); a = (c > .04) & (c0 < .02); n = cnt(a) >= 30; tot = 100 * (c[H] > .04).mean(); o = []
    for i in (1, 0, 2):
        f = fine(np.ascontiguousarray(v[..., i]))[:h * C, :wd * C]; x = cut(f * fs[i]); o += [np.median((x / V[..., i])[good]), np.median((x / np.sqrt(V[..., i] * np.maximum(cut(f * f), 1e-9)))[good])]
    print('%-34s new weave on %3d glints (%.1f %%), any weave %.2f %% of the halo | finest detail kept, alike: green %.3f %.3f  red %.3f %.3f  blue %.3f %.3f' % (name, n.sum(), 100 * n.mean(), tot, *o), flush=True)
told('today', upright(w, s.today)); old = upright(w, l.make(s, A=0, B=0, C='old', D=0)[0]); told('reviewed Q3', old); r4, m, _ = l.make(s); told('ROUND 4', upright(w, r4))
for n, C_ in (('C as reviewed (4 blurs, laid beside)', 'old'), ('no C at all', 'none'), ('mean of all planes everywhere', 'mean'), ('1 time', 1.), ('3 times', 3.)): told(n, upright(w, l.make(s, C=C_)[0]))
def guard(x, blurs=4, f=1.):
    g = x
    for _ in range(blurs): g = l.sm(g)
    return x - np.where(g * x > 0, np.sign(x) * np.minimum(f * abs(g), abs(x)), 0)
old_ = l.fine_diff
for n, a in (('as reviewed but never more than is there', dict(blurs=4, f=1.)), ('one blur, once, never more', dict(blurs=1, f=1.))): l.fine_diff = lambda x, C, a=a: guard(x, **a); told(n, upright(w, l.make(s)[0]))
def plain(x, C): return x - l.sm(x)
l.fine_diff = plain; told('one blur, once, laid beside', upright(w, l.make(s)[0])); l.fine_diff = lambda x, C: x - 2 * l.sm(x); told('one blur, twice, laid beside', upright(w, l.make(s)[0])); l.fine_diff = lambda x, C: .5 * x; told('MUST LOSE: half the differences', upright(w, l.make(s)[0]))
