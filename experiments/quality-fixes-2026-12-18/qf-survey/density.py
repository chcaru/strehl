"""Lane qf-survey, check of the review's follow-up: how the reader's half-height width depends on the
sampling density and on the span, on synthetic tile curves whose true half-height width is known.

    python -I density.py OUT.txt

The review emulated each planned cluster by night 11's long frames, 45 units apart outside the 9-unit
core, so a cluster planned at 28 or 31.5 units was read at 45. This asks what the density alone does.
Each tile: floor + peak * shape((x - c) / s), the shape Gaussian or a squared Lorentzian (heavier tails),
scaled so its half-height width (of the curve above its floor) is W; peak over floor 10 to 60; the
peaks c spread over a subject of `depth` units; 3 % multiplicative noise. The reader is the review's
port (`replay_step.half_widths`, the engine's `half_width` with the 10th-percentile floor). Readings are
the median over tiles (at least 30), as `step_from`; each geometry over 40 placements of the subject.
"""
import pathlib
import sys

import numpy as np

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / 'reviews' / 'qf-survey'))
from replay_step import half_widths  # noqa: E402

rng = np.random.default_rng(20261218)


def curves(pos, W, shape, depth, tiles=400):
    c = rng.uniform(-depth / 2, depth / 2, tiles)
    ratio = rng.uniform(10, 60, tiles)
    d = (pos[:, None] - c[None, :])
    if shape == 'gauss':
        s = W / (2 * np.sqrt(2 * np.log(2)))
        f = np.exp(-d ** 2 / (2 * s ** 2))
    elif shape == 'lorentz2':  # squared Lorentzian: (1 + (d/a)^2)^-2, half height at d = a sqrt(sqrt(2) - 1)
        a = (W / 2) / np.sqrt(np.sqrt(2) - 1)
        f = (1 + (d / a) ** 2) ** -2
    else:  # 'tail<t>': a Gaussian core and a broad defocus pedestal of height t, 6 widths wide, the
        # core narrowed so the sum's half-height width stays W
        tail = float(shape[4:])
        s = W / (2 * np.sqrt(2 * np.log(2)))
        for _ in range(30):
            g = lambda x: np.exp(-x ** 2 / (2 * s ** 2)) + tail / (1 + (x / (3 * W)) ** 2)
            top = g(0.0)
            xs = np.linspace(0, 3 * W, 30001)
            h = xs[np.argmax(g(xs) < top / 2)]
            s *= (W / 2) / h
        f = np.exp(-d ** 2 / (2 * s ** 2)) + tail / (1 + (d / (3 * W)) ** 2)
    E = 1.0 + ratio[None, :] * f
    return E * rng.normal(1, 0.03, E.shape)


def reading(pos, W, shape, depth):
    vals = []
    for _ in range(40):
        off = rng.uniform(-W, W)
        p = np.sort(pos + off)
        w = half_widths(p, curves(p, W, shape, depth))
        w = np.sort(w[~np.isnan(w)])
        if len(w) >= 30:
            vals.append(w[int(round((len(w) - 1) * 0.5))])
    return (np.median(vals) / W - 1) * 100 if vals else None


def lattice(spacing, count):
    return (np.arange(count) - (count - 1) / 2) * spacing


SHAPES = sys.argv[2].split(',') if len(sys.argv) > 2 else ['gauss', 'lorentz2']
out = []
for W, depth, rng_units, tag in ((126.0, 6000.0, 8000.0, 'close-up: width 126, subject 6,000, grid over 8,000'),
                                 (45.0, 1350.0, 1600.0, '1x: width 45, subject 1,350, grid over 1,600'),
                                 (58.0, 1350.0, 1600.0, '1x: width 58, subject 1,350, grid over 1,600')):
    out.append(f'# {tag}  (reading against the true width, %)')
    for shape in SHAPES:
        rows = []
        for name, pos in (
                ('every long 45 apart (the reference 125.8 at night 11)', np.arange(-rng_units / 2, rng_units / 2, 45.0)),
                ('grid at W / 2 (2 a width)', np.arange(-rng_units / 2, rng_units / 2, W / 2)),
                ('grid at W (1 a width)', np.arange(-rng_units / 2, rng_units / 2, W)),
                ('cluster before: 25 x W/5 (4.8 widths)', lattice(W / 5, 25)),
                ('cluster known: 41 x W/4 (10 widths)', lattice(W / 4, 41)),
                ('the same emulated at 45 (the review)', np.unique(np.round(lattice(W / 4, 41) / 45) * 45)),
                ('cluster seeded: 55 x W/4.5 (12 widths)', lattice(W / 4.5, 55)),
                ('cluster known, memory 2 x truth: 41 x W/2', lattice(W / 2, 41)),
                ('cluster known, memory 0.7 x truth: 41 x 0.7W/4', lattice(0.7 * W / 4, 41)),
                ('fall-back: the grid at W and that cluster (41 x W/4)',
                 np.union1d(np.arange(-rng_units / 2, rng_units / 2, W), lattice(W / 4, 41))),
        ):
            r = reading(pos, W, shape, depth)
            rows.append(f'  {shape:8s} {name:55s} ' + ('no width' if r is None else f'{r:+.1f} %'))
        out.extend(rows)
text = '\n'.join(out) + '\n'
pathlib.Path(sys.argv[1]).write_text(text, encoding='utf-8')
print(text)
