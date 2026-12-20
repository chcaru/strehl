"""qf-chroma controls, run before any measure is trusted.

    python -I controls.py <render log for the camera matrix>

1. Lent-chroma metric made to fail: a synthetic vertical edge between a bright saturated surface (camera RGB
   0.45 / 0.60 / 0.12, yellow-green) and a dark one of another colour (0.02 / 0.05 / 0.06, blue-grey, a twelfth
   of the green), no noise. The default smoothing provably moves the bright side's colour difference onto the
   dark side. Expect: dark side ratio well over 1 for the default arm; exactly 1.000 for the raw arm against
   itself; the guided arm near 1.
2. The same edge with one frame's noise from a model (gain 0.37 DN/e, floor 3 DN, range 14848 DN): does the
   class split survive noise, and does the metric still read near 1 for raw against the noiseless truth?
3. Flat control: a flat bright patch with that noise. The lend metric has no edge to read (no dark pixels in
   the class); colour noise default against raw shows how much the smoothing quiets.
4. Infinite range: guided with k = 1e6 against the default smoothing (should agree to float rounding).
"""
import sys

import numpy as np

import chromalib as L

c = L.cam_from_out(sys.argv[1])
ci = np.linalg.inv(c)
RANGE, GAIN, FLOOR = 14848.0, 0.37, 3.0
white, black = 1.5, 0.0  # classes: bright lum 0.55 under white, dark lum 0.05 over white / 64
n = 120
bright = np.array([0.45, 0.60, 0.12], np.float32)
dark = np.array([0.02, 0.05, 0.06], np.float32)
cam = np.empty((n, n, 3), np.float32)
cam[:, :60] = bright
cam[:, 60:] = dark


def arms(cam_in):
    return {'raw': cam_in, 'default': L.smooth_chroma(cam_in),
            'guided k3': L.guided(cam_in, RANGE, GAIN, FLOOR, 3.0),
            'guided-dark k3': L.guided(cam_in, RANGE, GAIN, FLOOR, 3.0, dark_only=True)}


def report(title, truth_cam, cams):
    t_out = (truth_cam @ ci.T)
    cl = L.classes(t_out, truth_cam, white, black)
    lab_t = L.oklab(t_out)
    print(title)
    for name in ('bright', 'dark', 'flat'):
        print('  class %-6s %6d px' % (name, cl[name].sum()))
    for arm, a in cams.items():
        lab = L.oklab(a @ ci.T)
        row = []
        for name in ('bright', 'dark', 'flat'):
            m = L.measure(lab_t, lab, cl[name])
            row.append('%s %s' % (name, 'n/a' if m is None else 'x%.3f noise %.2f/%.2f' % (m['ratio'], m['na'], m['nb'])))
        print('  %-15s %s' % (arm, '; '.join(row)))


report('1. noiseless edge, against the noiseless truth', cam, arms(cam))
rng = np.random.default_rng(11)


def noisy(x):
    s = np.maximum(x * RANGE, 0)
    return (x + rng.normal(0, 1, x.shape) * np.sqrt(GAIN * s + FLOOR ** 2) / RANGE).astype(np.float32)


report('2. the edge with one frame of model noise, against the noiseless truth', cam, arms(noisy(cam)))
flat = np.tile(bright, (n, n, 1)).astype(np.float32)
report('3. flat bright patch with model noise, against the noiseless truth', flat, arms(noisy(flat)))
x = noisy(cam)
a, b = L.smooth_chroma(x), L.guided(x, RANGE, GAIN, FLOOR, 1e6)
print('4. guided at k = 1e6 against the default smoothing: max |difference| %.3g (values up to %.3g)' % (
    np.abs(a - b).max(), np.abs(a).max()))
