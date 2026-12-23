"""A peek that first finds the subject's focus: single 1.6 s frames over the lens's travel, then finer, then 6 and 25 s.

    JAV_BASE=<a new folder> python -B find-focus.py

Coarse: 14 places from 5,000 to 63,000. Fine: 7 places between the best one's neighbours. Score of a frame: the 98th
percentile over blocks of `sharpest`'s measure (fine detail over the noise), so one sharp part of the subject is enough.
The guard, the hold and the restore are peek.py's.
"""
import importlib.util
import json
import pathlib
import sys

sys.dont_write_bytecode = True
import numpy as np  # noqa: E402

import jav  # noqa: E402
import paper  # noqa: E402
import peek  # noqa: E402

spec = importlib.util.spec_from_file_location('look', pathlib.Path(__file__).with_name('peek-look.py'))
look = importlib.util.module_from_spec(spec)
spec.loader.exec_module(look)
T = 1048586


def score(path, size=200):
    gs = look.greens(*look.opened(path, look.bayer))
    g = (gs[0] + gs[1]) / 2
    f = look.gaussian_filter
    d = np.abs(f(g, .7) - f(g, 2.5)) / np.sqrt(look.READ ** 2 + look.GAIN * np.maximum(f(g, 8), 0))
    h, w = d.shape[0] // size, d.shape[1] // size
    b = np.percentile(d[:h * size, :w * size].reshape(h, size, w, size).transpose(0, 2, 1, 3)[:, :, ::3, ::3].reshape(h, w, -1), 95, axis=2)
    return float(np.percentile(b, 98)), b


def sweep(name, positions):
    """Frames at rising places, each scored. {position: score}"""
    before = name
    jav.guarded()
    folder = paper.tried(before, lambda: run_at(name, positions))
    out = {}
    for (_c, p), at in zip(paper.frames(folder), positions):
        out[at], blocks = score(p)
        with (jav.BASE / 'focus.jsonl').open('a') as f:
            f.write(json.dumps({'sweep': name, 'position': at, 'score': out[at], 'blocks': np.round(blocks, 2).tolist()}) + '\n')
    jav.say(name, json.dumps({k: round(v, 2) for k, v in out.items()}))
    return out


def run_at(name, positions, codes=None):
    """paper.run with a place for each frame."""
    real = jav.cmd

    def cmd(op, **k):
        if op == 'capture_positions':
            k['positions'] = positions
        return real(op, **k)
    jav.cmd = cmd
    try:
        return paper.run(name, positions[0], codes or [T] * len(positions))
    finally:
        jav.cmd = real


def frames_at_focus(name, _at, codes):
    """Stands in for peek.py's one run."""
    coarse = sweep('coarse', [round(x) for x in np.linspace(5000, 63000, 14)])
    top = max(coarse, key=coarse.get)
    lo, hi = max(1800, top - 3900), min(63300, top + 3900)
    fine = sweep('fine', [round(x) for x in np.linspace(lo, hi, 7)])
    best = max({**coarse, **fine}.items(), key=lambda kv: kv[1])[0]
    jav.say('best focus', best)
    return run_at(name, [best] * len(codes), codes)


if __name__ == '__main__':
    jav.BASE.mkdir(parents=True, exist_ok=True)
    jav.beat()

    class Once:
        run = staticmethod(frames_at_focus)
        tried = staticmethod(lambda name, fn: fn())
        adopt = staticmethod(paper.adopt)
    peek.paper = Once
    peek.main()
