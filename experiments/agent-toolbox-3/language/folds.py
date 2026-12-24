"""The focus fold written in the calculus, over the placed planes of a real stack.

The dump holds, per plane, twelve site planes and the noise of the green light (a merge place is two
picture places a side). `SITES[c][k]` is colour c's plane at site k: (0,0), (1,0), (0,1), (1,1)."""
import sys, glob, re
import numpy as np
from look import *

DUMP = 'G:/strehl-work/qf-review-hazerule/dump-sternocera'
SITES = [[0, 6, 8, 10], [4, 1, 2, 11], [5, 7, 9, 3]]
SIZE = {0: (1792, 1408, 1792, 640), 1: (1024, 1024, 0, 896)}
POWERS = [8.0, 8.0, 8.0, 8.0, 7.84, 5.6, 4.0]
LEVELS = 7


def betas():
    line = [l for l in open(f'{DUMP}/notes.txt') if l.startswith('frame pass 2')]
    b = [[float(v) for v in re.search(r'beta \[(.*?)\]', l)[1].split(',')] for l in line]
    return np.median(np.array(b), 0)

def open_planes(s, name, region, crop, every=1):
    w, h, x, y = SIZE[region]
    files = sorted(glob.glob(f'{DUMP}/p2-f*-r{region}.f32'))[::every]
    r = s.ask(cmd='stack', name=name, paths=files, w=w, h=h, crop=crop, channels=list(range(13)))[0]
    s.stack_size = {'w': r['w'], 'h': r['h']}
    return r

def evidence(luma, var, beta, least=None):
    """How sharp each plane is at each size, in units of its own noise; coarse sizes also hear the
    finer ones (strehl_core::pyramid's rule: ratio 2, gate 2)."""
    out, ev = [], None
    noise = var
    for k, d in enumerate(sizes(luma, LEVELS)[:-1]):
        e = soften(d * d) / (high(noise * float(beta[k]), 1.0) if least is None else noise * float(beta[k]) + least)
        ev = e if ev is None else 2.0 * shrink(ev) + e
        out.append(ev)
        noise = shrink(noise)
    return out

def votes(ev):
    """Evidence to the power the engine uses, beside the best plane there, so nothing overflows.
    Below two units of noise a plane has no say."""
    out = []
    for e, p in zip(ev, POWERS):
        best = high(most(e, PLANES), 1e-20)
        w = (e / best) ** p
        # Where no plane rises above noise every plane counts alike.
        out.append(where(best > 2.0, where(e > 2.0, w, 0.0), 1.0))
    return out

def fold(light, votes_, into=lambda v: v, back=lambda v: v):
    """The focus fold: the light taken apart by size, each size the mean over the planes by their
    votes, put together again. `into` and `back` say in what measure of light the mean is taken."""
    return back(joined(into(light), votes_ + [shrink(votes_[-1])], PLANES, LEVELS))

def all_sites(w, make, votes_in='light'):
    """Runs `make` on all twelve site planes under one set of votes."""
    b = betas()
    luma, noise = 0.5 * (w.plane(1) + w.plane(2)), w.plane(12)
    if votes_in == 'stops':
        # The same evidence, judged as contrast: a blurred flash is bright, but it has no contrast.
        there = high(mean(luma, over=near(2.0 / w.g.long_edge)), 0.0) + FLOOR
        ev = evidence(log2(high(luma, 0.0) + FLOOR), noise / (there * there) * 2.0814, b, 0.05 ** 2)
    else: ev = evidence(luma, noise, b)
    v = votes(ev)
    return Field(w.g, [i for c in SITES for i in make(w.plane(*c), v).ids])

in_light = lambda f, v: fold(f, v)
FLOOR = 24.0
in_stops = lambda f, v: fold(f, v, lambda x: log2(high(x, 0.0) + FLOOR), lambda x: exp2(x) - FLOOR)
def held(f, v):
    """In stops, and no place darker or brighter than the planes ever saw it."""
    return clip_to(in_stops(f, v), least(f, PLANES), most(f, PLANES))
def levelled(f, v, size=32.0):
    """Fine detail as the fold in stops has it, and its level, over about `size` merge places, as the
    fold in light has it (whose sums are right), held to the planes as above."""
    a, b = in_stops(f, v), in_light(f, v)
    wide = lambda x: high(mean(x, over=near(size / f.g.long_edge)), 0.0) + FLOOR
    return clip_to((a + FLOOR) * (wide(b) / wide(a)) - FLOOR, least(f, PLANES), most(f, PLANES))
clip_to = lambda x, lo, hi: high(-high(-x, -hi), lo)
in_roots = lambda f, v: fold(f, v, lambda x: sqrt(high(x, 0.0) + FLOOR), lambda x: x * x - FLOOR)

def weave(v):
    """Twelve site planes to one picture, twice the size."""
    h, w, _ = v.shape
    o = np.empty((2 * h, 2 * w, 3), np.float32)
    for c in range(3):
        for k, (dx, dy) in enumerate([(0, 0), (1, 0), (0, 1), (1, 1)]): o[dy::2, dx::2, c] = v[..., 4 * c + k]
    return o

def port(w, light=lambda h, f: f, vote=lambda h, v, k: v, share=lambda h: 1.0, back=lambda v: v):
    """The engine port's three functions (engine-ports.md) said in the calculus. `h` is the text's own
    world: `h.z` is the plane's number. The votes are taken from the light as it was captured."""
    b = betas()
    ev = evidence(0.5 * (w.plane(1) + w.plane(2)), w.plane(12), b)
    vs, z = [], w.z
    class Here: pass
    for k, (e, p) in enumerate(zip(ev, POWERS)):
        best = high(most(e, PLANES), 1e-20)
        here = Here(); here.z = z                 # the plane's number, on this size's own grid
        vs.append(where(best > 2.0, vote(here, where(e > 2.0, (e / best) ** p, 0.0), k), share(here)))
        z = shrink(z)
    vs.append(shrink(vs[-1]))
    sites = [[light(w, w.plane(*[SITES[c][k] for c in range(3)]))[c] for k in range(4)] for c in range(3)]
    f = Field(w.g, [i for c in sites for v in c for i in v.ids])
    return back(clip_to(joined(f, vs, PLANES, LEVELS), least(f, PLANES), most(f, PLANES)))
